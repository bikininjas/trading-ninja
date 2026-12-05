
"""Univers Kraken et mesures de liquidité utilisées par le PoC."""

from collections import Counter
from decimal import InvalidOperation, ROUND_CEILING
from typing import Any

import ccxt

from app.core.env import read_dotenv, repo_root
from app.exchange.kraken import KrakenMarketInfo, build_exchange, market_info
from app.market.feed import FeedError, closed_candles, validate_cached_candles
from app.poc.strategy import BAR, D, Policy

NON_TRADING_BASES = frozenset("""
    AUD CAD CHF EUR GBP JPY USD USDT USDC DAI EURC EURT EURS GBPT FDUSD
    EURCV EUROP EURI AEUR
    PYUSD RLUSD TUSD USDP USDG USDE USDS USD1 USDD USDQ EURQ
""".split())
MARKET_ERRORS = (ccxt.BaseError, FeedError, ValueError, KeyError, TypeError, InvalidOperation)


def public_exchange():
    exchange = build_exchange()
    exchange.timeout = 8_000
    return exchange


def account_cash() -> D:
    values = read_dotenv(repo_root() / ".env.local")
    key = values.get("KRAKEN_API_KEY", "")
    secret = values.get("KRAKEN_SECRET_KEY", "")
    if not key or not secret:
        raise ValueError("Clé Kraken ou secret absent de .env.local")
    exchange = build_exchange(api_key=key, secret=secret)
    exchange.timeout = 8_000
    try:
        # BalanceEx ajoute les crédits et fonds engagés dans les ordres.
        balances = exchange.privatePostBalanceEx()["result"]
        euro = balances.get("ZEUR", balances.get("EUR", {}))
        return max(D(0), number(euro.get("balance", "0")) - number(euro.get("hold_trade", "0")))
    finally:
        exchange.session.close()


def number(value: Any) -> D:
    result = D(str(value))
    if not result.is_finite():
        raise ValueError("Valeur de marché non finie")
    return result


def spot_eur(exchange, symbol: str) -> KrakenMarketInfo:
    raw = exchange.market(symbol)
    if (raw.get("quote") != "EUR" or raw.get("base") in NON_TRADING_BASES
            or raw.get("type") != "spot" or raw.get("tokenized")
            or raw.get("info", {}).get("status") != "online"):
        raise ValueError("Paire crypto spot EUR indisponible")
    info = market_info(exchange, symbol)
    limits = info.constraints
    if not info.active or min(limits.amount_step, limits.min_amount, limits.price_tick) <= 0 or limits.min_notional < 0:
        raise ValueError("Contraintes Kraken invalides")
    return info


def spread(bid: D, ask: D) -> D:
    if bid <= 0 or ask < bid:
        raise ValueError("Meilleure offre/demande invalide")
    return (ask - bid) / ((ask + bid) / 2)


def shortlist(exchange, policy: Policy, cash: D, *, tickers=None) -> tuple[list[KrakenMarketInfo], Counter]:
    if tickers is None:
        tickers = exchange.fetch_tickers()
    accepted = []
    counts = Counter()
    budget = min(D("10"), cash * policy.exposure)
    for symbol in sorted(exchange.markets):
        raw = exchange.markets[symbol]
        if raw.get("quote") != "EUR" or not raw.get("spot"):
            continue
        counts["spot_eur"] += 1
        try:
            info = spot_eur(exchange, symbol)
            ticker = tickers.get(symbol, {})
            bid, ask = number(ticker.get("bid")), number(ticker.get("ask"))
            if spread(bid, ask) > policy.max_spread:
                counts["spread"] += 1
                continue
            if number(ticker.get("quoteVolume") or 0) < policy.min_volume:
                counts["volume"] += 1
                continue
            rules = info.constraints
            raw_amount = max(rules.min_amount, rules.min_notional / ask)
            amount = (raw_amount / rules.amount_step).to_integral_value(rounding=ROUND_CEILING) * rules.amount_step
            if amount * ask > budget:
                counts["minimum"] += 1
                continue
            accepted.append(info)
        except MARKET_ERRORS:
            counts["ineligible_or_missing"] += 1
    counts["eligible"] = len(accepted)
    return accepted, counts


def rotation(markets: list[KrakenMarketInfo], close: int, limit: int) -> list[KrakenMarketInfo]:
    if len(markets) <= limit:
        return markets
    offset = (close // BAR * limit) % len(markets)
    return (markets[offset:] + markets[:offset])[:limit]


def candles_at(exchange, symbol: str, tf: str, limit: int, cutoff: int) -> list[list]:
    rows = closed_candles(exchange, symbol, tf, limit, now_ms=cutoff, attempts=2)
    if not rows:
        raise FeedError("Historique vide")
    # Vérifie aussi les valeurs et la fraîcheur sur les fenêtres effectivement utilisées.
    return rows


def valid_window(rows: list[list], tf: str, cutoff: int) -> list[list]:
    validate_cached_candles(rows, tf, cutoff)
    return rows


def book_levels(book: dict, side: str) -> list[tuple[D, D]]:
    levels = [(number(row[0]), number(row[1])) for row in book[side]]
    if not levels or any(price <= 0 or volume <= 0 for price, volume in levels):
        raise ValueError("Carnet absent ou invalide")
    return sorted(levels, reverse=side == "bids")


def depth_price(levels: list[tuple[D, D]], amount: D) -> D:
    """Prix du dernier niveau consommé, utilisé sur toute la taille par prudence."""
    remaining = amount
    for price, volume in levels:
        remaining -= volume
        if remaining <= 0:
            return price
    raise ValueError("Profondeur de carnet insuffisante")
