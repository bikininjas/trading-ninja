
"""Adaptateur local Kraken vers le moteur LIVE et son journal PostgreSQL."""

import argparse
from itertools import zip_longest
import asyncio
import json
import os
import re
import sqlite3
import sys
import threading
import time

import asyncpg
from contextlib import closing
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace

from app.api.service import build_status, jsonable
from app.core.coordination import financial_guard
from app.core.env import read_dotenv, repo_root
from app.core.settings import load_settings
from app.db.repository import PostgresRepository
from app.exchange.kraken import build_exchange, verify_key_permissions
from app.llm.client import LLMSignal
from app.main import _run
from app.market.feed import FeedError
from app.poc.engine import book
from app.poc.market import MARKET_ERRORS, candles_at, depth_price, number, shortlist, spot_eur, spread, valid_window
from app.poc.strategy import BAR, WARMUP, Policy, signal_for
from app.runtime.reconciliation import inspect_exchange

ROOT = repo_root()
CONFIG = ROOT / "data" / "kraken-live.env"
WATCHLIST = ROOT / "data" / "kraken-live-watchlist.json"
DEFAULT_WATCHLIST = ("BTC/EUR", "SOL/EUR", "DOT/EUR", "ALGO/EUR")
MODE = "LIVE"
MAX_SPREAD = D("0.006")
MIN_VOLUME = D("20000")
WATCHLIST_LIMIT = 24


def symbols() -> tuple[str, ...]:
    try:
        values = json.loads(WATCHLIST.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return DEFAULT_WATCHLIST
    if (not isinstance(values, list) or not 1 <= len(values) <= WATCHLIST_LIMIT
            or any(not isinstance(value, str) or not re.fullmatch(r"[A-Z0-9.]{1,20}/EUR", value)
                   for value in values)):
        raise ValueError("Liste de paires Kraken invalide")
    return tuple(dict.fromkeys(values))


def rotated_symbols():
    watchlist = symbols()
    shift = (time.time_ns() // 1_000_000 // BAR) % len(watchlist)
    return watchlist[shift:] + watchlist[:shift]


def diversify(eligible, tickers, preferred):
    ranked = sorted(eligible, key=lambda symbol: (-number(tickers[symbol]["quoteVolume"]), symbol))
    selection = list(dict.fromkeys(symbol for symbol in preferred if symbol in ranked))
    if len(selection) >= WATCHLIST_LIMIT:
        return selection[:WATCHLIST_LIMIT]
    bands = [ranked[len(ranked) * index // 3:len(ranked) * (index + 1) // 3] for index in range(3)]
    for band in bands:
        band.sort(key=lambda symbol: spread(number(tickers[symbol]["bid"]), number(tickers[symbol]["ask"])))
    for group in zip_longest(*bands):
        for symbol in group:
            if symbol is not None and symbol not in selection:
                selection.append(symbol)
                if len(selection) == WATCHLIST_LIMIT:
                    return selection
    return selection


async def discover(exchange, settings, watchlist):
    balances = (await asyncio.to_thread(exchange.privatePostBalanceEx))["result"]
    _, free = available_eur(balances)
    await asyncio.to_thread(exchange.load_markets)
    tickers = await asyncio.to_thread(exchange.fetch_tickers)
    policy = Policy(min_volume=MIN_VOLUME, max_spread=MAX_SPREAD, exposure=settings.risk.max_notional_pct)
    eligible, counts = shortlist(exchange, policy, free, tickers=tickers)
    chosen = diversify((info.symbol for info in eligible), tickers, watchlist)
    return {"watchlist": chosen, "eligible": counts["eligible"], "available_eur": free}


def settings_for_list(watchlist):
    keys = read_dotenv(ROOT / ".env.local")
    return load_settings(env_file=CONFIG, use_environment=False, overrides={
        "EXCHANGE_ID": "kraken", "TRADING_MODE": "live",
        "EXCHANGE_SANDBOX_MODE": "false", "I_UNDERSTAND_REAL_MONEY": "true",
        "KRAKEN_API_KEY": keys.get("KRAKEN_API_KEY", ""),
        "KRAKEN_SECRET_KEY": keys.get("KRAKEN_SECRET_KEY", ""),
        "TRADING_SYMBOL": watchlist[0], "TRADING_SYMBOLS": ",".join(watchlist),
        "QUOTE_CURRENCY": "EUR", "RISK_PROFILE": "prudent", "MAX_OPEN_POSITIONS": "1",
        "MAX_POSITION_NOTIONAL_QUOTE": "9.37", "MAX_NOTIONAL_PCT": "0.80",
        "SMALL_ACCOUNT_FULL_ALLOCATION": "true", "SMALL_ACCOUNT_MAX_RISK_PCT": "0.03",
        "RISK_PER_TRADE_PCT": "0.03", "MACRO_EMA_PERIOD": "50",
        "TREND_BUFFER_PCT": "0", "STOP_ATR_MULTIPLE": "2",
        "TAKE_PROFIT_R_MULTIPLE": "3", "MIN_NET_REWARD_TO_RISK": "1.15",
        "ENTRY_RULE_ENABLED": "false", "LLM_MODEL_NAME": "kraken-h4",
        "MARKET_INTEL_ENABLED": "false",
    })


def serialize_private_requests(exchange, state_path):
    """Sérialise la signature et l'envoi Kraken entre le dashboard et le moteur."""
    dispatch = exchange.request
    local = threading.local()

    def next_nonce():
        conn = local.connection
        row = conn.execute("SELECT value FROM last_nonce WHERE id=1").fetchone()
        value = max(time.time_ns() // 1_000_000, (row[0] + 1) if row else 0)
        conn.execute("INSERT OR REPLACE INTO last_nonce VALUES (1, ?)", (value,))
        return value

    def request(endpoint, api=("public",), *args, **kwargs):
        scope = api if isinstance(api, str) else api[0]
        if scope != "private":
            return dispatch(endpoint, api, *args, **kwargs)
        with closing(sqlite3.connect(state_path, timeout=30)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("CREATE TABLE IF NOT EXISTS last_nonce(id INTEGER PRIMARY KEY, value INTEGER)")
            local.connection = conn
            try:
                return dispatch(endpoint, api, *args, **kwargs)
            finally:
                # Même sur un timeout, Kraken peut déjà avoir reçu le nonce.
                conn.commit()
                del local.connection

    exchange.incrementing_nonce = next_nonce
    exchange.request = request
    return exchange


def desk_exchange(settings):
    exchange = build_exchange(api_key=settings.exchange.api_key, secret=settings.exchange.secret)
    exchange.timeout = 7500
    return serialize_private_requests(exchange, ROOT / "data" / "kraken-live-nonce.sqlite3")


class KrakenSignals:
    """Signaux déterministes du PoC, avec contrôles d'exécution actualisés."""

    def __init__(self, exchange):
        self.exchange = exchange

    async def propose(self, symbol, snapshot, context, *, has_position, **kwargs):
        now = int(snapshot.now.timestamp() * 1000)
        close = now // BAR * BAR
        action, reason = "HOLD", "Position suivie par le stop et l’objectif"
        if not has_position:
            try:
                spot_eur(self.exchange, symbol)
                rows = await asyncio.to_thread(candles_at, self.exchange, symbol, "4h", WARMUP + 4, close)
                rows = valid_window(rows[-WARMUP:], "4h", close)
                signal = signal_for(rows)
                if signal:
                    ticker = await asyncio.to_thread(self.exchange.fetch_ticker, symbol)
                    if number(ticker.get("quoteVolume") or 0) >= MIN_VOLUME:
                        action, reason = "BUY", signal.name
                    else:
                        reason = "Volume 24 h inférieur à 20 000 €"
                else:
                    reason = "Pas de cassure ou de rebond H4 confirmé"
            except MARKET_ERRORS as error:
                reason = "Données indisponibles (" + type(error).__name__ + ")"
        return LLMSignal(
            action, D(1) if action == "BUY" else D(0),
            "TRENDING_UP" if action == "BUY" else "RANGING",
            "LONG" if action == "BUY" else "NEUTRAL",
            reason, {"strategy": "kraken-h4"}, {"closed_at_ms": close}, "", 0,
        )

    async def entry_quote(self, symbol):
        try:
            bids, asks = await asyncio.to_thread(book, self.exchange, symbol)
            bid, ask = bids[0][0], asks[0][0]
            if spread(bid, ask) <= MAX_SPREAD:
                return ask
        except MARKET_ERRORS as error:
            raise FeedError("Carnet Kraken indisponible") from error
        raise FeedError("Spread au-delà de 0,60 %")

    async def entry_allowed(self, state, decision, fresh):
        try:
            if state.symbol not in symbols():
                return False
            bids, asks = await asyncio.to_thread(book, self.exchange, state.symbol)
            bid = depth_price(bids, decision.amount)
            ask = depth_price(asks, decision.amount)
            return (
                state.symbol in symbols()
                and datetime.now(timezone.utc) - fresh.now <= timedelta(seconds=5)
                and spread(bid, ask) <= MAX_SPREAD
                and bid > decision.stop_loss_price
                and decision.stop_loss_price * decision.amount >= state.info.constraints.min_notional
                and ask <= fresh.price * D("1.0005")
                and ask <= state.snapshot.price + state.snapshot.atr_14_h4
            )
        except MARKET_ERRORS:
            return False


async def fresh_heartbeat(repo) -> bool:
    beat = await repo.runtime_heartbeat(MODE)
    return beat is not None and datetime.now(timezone.utc) - beat < timedelta(seconds=30)


async def permission(repo, enabled):
    control = await repo.entry_control(MODE)
    if control["enabled"] == enabled:
        return control
    return await repo.set_entry_permission(
        MODE, enabled, control["revision"], reason="Dashboard Kraken", who="kraken-dashboard",
    )


def available_eur(balances):
    euro = balances.get("ZEUR", balances.get("EUR", {}))
    balance = number(euro.get("balance", "0"))
    free = max(D(0), balance - number(euro.get("hold_trade", "0")) - number(euro.get("credit_used", "0")))
    return balance, free


async def preflight(repo, exchange, watchlist):
    await asyncio.to_thread(verify_key_permissions, exchange)
    await asyncio.to_thread(exchange.load_markets)
    for symbol in watchlist:
        spot_eur(exchange, symbol)
    positions = await repo.open_positions(MODE)
    tracked = tuple(dict.fromkeys((*watchlist, *(position.symbol for position in positions))))
    managed_assets = {exchange.market(position.symbol)["base"] for position in positions}
    balances = (await asyncio.to_thread(exchange.privatePostBalance))["result"]
    extras = {
        exchange.safe_currency_code(asset) for asset, quantity in balances.items()
        if number(quantity) != 0
    } - managed_assets - {"EUR"}
    if extras:
        raise ValueError("Actifs non rapprochés sur Kraken (" + ", ".join(sorted(extras)) + ")")
    all_orders = await asyncio.to_thread(exchange.fetch_open_orders)
    if any(order.get("symbol") not in tracked for order in all_orders):
        raise ValueError("Ordre Kraken hors du périmètre du moteur")
    plan = await inspect_exchange(repo, exchange, MODE, tracked, quote_currency="EUR")
    if not plan.clean:
        raise ValueError("Écart compte/journal (" + ", ".join(item.code for item in plan.findings) + ")")


async def status(repo, settings, exchange, watchlist):
    report = await build_status(repo, settings)
    stats = await repo.dashboard_metrics(MODE)
    curve = await repo.equity_curve(MODE)
    entries = await repo.entry_control(MODE)
    positions = await repo.recent("positions", MODE, 25)
    result = {
        "watchlist": watchlist, "engine_online": await fresh_heartbeat(repo),
        "heartbeat": await repo.runtime_heartbeat(MODE),
        "entries_enabled": entries["enabled"], "entry_revision": entries["revision"],
        "state": report["state"], "position": report["position"], "recent": report["recent"],
        "closed": [row for row in positions if row["status"] == "CLOSED"][:10],
        "pnl": stats, "equity_curve": curve, "drawdowns": report["drawdowns"],
        "risk": {"per_trade": settings.risk.risk_per_trade_pct,
                 "max_exposure": settings.risk.max_notional_pct,
                 "max_order_eur": settings.risk.max_position_notional_quote},
    }
    try:
        balances = (await asyncio.to_thread(exchange.privatePostBalanceEx))["result"]
        total, cash = available_eur(balances)
        orders = await asyncio.to_thread(exchange.privatePostOpenOrders)
        result["account"] = {
            "eur_total": total, "eur_available": cash,
            "open_orders": len(orders["result"]["open"]),
            "assets": {
                asset: data["balance"] for asset, data in balances.items()
                if number(data.get("balance", "0")) != 0
            },
            "verified_at": datetime.now(timezone.utc),
        }
    except (AttributeError, *MARKET_ERRORS):
        result["account"] = None
    return result


async def operate(command, *, serve_guard=False):
    if command == "serve" and os.environ.get("I_UNDERSTAND_REAL_MONEY") != "true":
        raise ValueError("Confirmation du mode réel requise")
    watchlist = symbols()
    config = settings_for_list(watchlist)
    if command == "serve" and not serve_guard:
        # Verrou de présence avant le prévol et la suspension des entrées.
        lock = await asyncpg.connect(**config.database().asyncpg_kwargs())
        try:
            if not await lock.fetchval("SELECT pg_try_advisory_lock(5390601031)"):
                raise ValueError("Un moteur Kraken local est déjà lancé")
            return await operate(command, serve_guard=True)
        finally:
            await lock.close()
    repo = await PostgresRepository.connect(config.database())
    exchange = desk_exchange(config)
    try:
        if command == "status":
            return await status(repo, config, exchange, watchlist)
        if command == "discover":
            return await discover(exchange, config, watchlist)
        if command == "pause":
            return await permission(repo, False)
        if command == "resume":
            async with financial_guard(repo, MODE):
                if not await fresh_heartbeat(repo):
                    raise ValueError("Démarrez d’abord la surveillance réelle")
                return await permission(repo, True)
        async with financial_guard(repo, MODE):
            await preflight(repo, exchange, watchlist)
            if command == "serve":
                if await fresh_heartbeat(repo):
                    raise ValueError("Un moteur réel est déjà actif")
                await permission(repo, False)
        if command == "check":
            return {"ready": True, "watchlist": watchlist, "mode": MODE}
    finally:
        exchange.session.close()
        await repo.close()
    args = SimpleNamespace(config=None, status=False, no_warmup=True, serve=True, serve_cycles=0)
    return await _run(args, settings=config, signal_factory=KrakenSignals, candidate_symbols=rotated_symbols,
                      exchange_factory=desk_exchange)


def main():
    parser = argparse.ArgumentParser(description="Commandes du dashboard Kraken")
    parser.add_argument("command", choices=("status", "check", "serve", "pause", "resume", "discover"))
    args = parser.parse_args()
    try:
        result = asyncio.run(operate(args.command))
        if args.command == "serve":
            return result
        print(json.dumps(jsonable(result), ensure_ascii=False))
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as error:
        # Les messages réseau privés peuvent contenir des informations du compte.
        message = str(error) if isinstance(error, ValueError) else type(error).__name__
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
