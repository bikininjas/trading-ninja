
"""Cycle prospectif et rejeu H4 avec le même signal, pare-feu et portefeuille."""

from collections import Counter
from decimal import Decimal
from time import time_ns

from app.execution.paper import PaperBroker
from app.market.feed import FeedError, TIMEFRAME_MS
from app.poc.market import (
    MARKET_ERRORS, book_levels, candles_at, depth_price, number,
    rotation, shortlist, spot_eur, spread, valid_window,
)
from app.poc.portfolio import DAY, Portfolio
from app.poc.strategy import BAR, D, EVALUATION_DELAY_MS, WARMUP, Policy, Signal, approve, signal_for

MONITOR_BAR = TIMEFRAME_MS["1h"]
HISTORY_SYMBOLS = (
    "BTC/EUR", "ETH/EUR", "SOL/EUR", "XRP/EUR", "ADA/EUR", "LINK/EUR",
    "ATOM/EUR", "DOT/EUR", "ALGO/EUR", "GRT/EUR", "XLM/EUR", "INJ/EUR",
    "AAVE/EUR", "UNI/EUR", "ARB/EUR", "FET/EUR",
)


def now_ms() -> int:
    return time_ns() // 1_000_000


def book(exchange, symbol: str):
    data = exchange.fetch_order_book(symbol, limit=20)
    bids, asks = book_levels(data, "bids"), book_levels(data, "asks")
    spread(bids[0][0], asks[0][0])
    return bids, asks


def try_entry(portfolio: Portfolio, policy: Policy, broker: PaperBroker, info,
              signal: Signal, price: D, at: int, next_bar: int, bids=None, asks=None) -> bool:
    decision = approve(info.symbol, signal, price, at, portfolio.account(at), info.constraints, policy)
    if not decision.approved:
        portfolio.count(str(decision.rejection_code))
        return False

    if bids is not None and asks is not None:
        try:
            bid = depth_price(bids, decision.amount)
            ask = depth_price(asks, decision.amount)
            if ask > price or bid <= decision.stop_loss_price or spread(bid, ask) > policy.max_spread:
                portfolio.count("execution_spread_or_depth")
                return False
        except ValueError:
            portfolio.count("execution_spread_or_depth")
            return False
    return portfolio.open(info.symbol, signal.name, at, next_bar, price, decision, info.constraints, broker)


def manage_bar(portfolio, policy, broker, rules, row, at: int) -> bool:
    position = portfolio.position
    bid_factor = 1 - policy.max_spread / 2
    bid_row = [row[0], *(number(value) * bid_factor for value in row[1:5])]
    if position.pending_exit:
        return portfolio.mark_or_exit(at, bid_row[1], broker, rules, position.pending_exit)
    trigger = broker.exit_trigger(position.stop, position.target, bid_row)
    if trigger:
        return portfolio.mark_or_exit(at, trigger[0], broker, rules, trigger[1])
    reason = "TIME_EXIT" if at - position.opened_at >= policy.max_hold_bars * BAR else None
    return portfolio.mark_or_exit(at, bid_row[4], broker, rules, reason)


def monitor(exchange, portfolio: Portfolio, policy: Policy, broker: PaperBroker, cutoff: int) -> str:
    position = portfolio.position
    if position is None:
        return "flat"
    try:
        rules = spot_eur(exchange, position.symbol).constraints
        history_error = None
        try:
            # Un redémarrage rattrape les bougies entièrement postérieures au fill.
            if position.next_bar + MONITOR_BAR <= cutoff:
                rows = candles_at(exchange, position.symbol, "1h", 720, cutoff)
                rows = [row for row in rows if row[0] >= position.next_bar]
                valid_window(rows, "1h", cutoff)
                if rows[0][0] != position.next_bar:
                    raise FeedError("Historique de position discontinu")
                for row in rows:
                    at = row[0] + MONITOR_BAR
                    if manage_bar(portfolio, policy, broker, rules, row, at):
                        return "closed"
                    position.next_bar = at
        except MARKET_ERRORS as error:
            history_error = type(error).__name__

        bids, _ = book(exchange, position.symbol)
        bid = depth_price(bids, position.amount)
        at = now_ms()
        reason = position.pending_exit
        if reason is None and bid <= position.stop:
            reason = "STOP_LOSS"
        elif reason is None and bid >= position.target:
            reason = "TAKE_PROFIT"
        elif reason is None and at - position.opened_at >= policy.max_hold_bars * BAR:
            reason = "TIME_EXIT"
        if portfolio.mark_or_exit(at, bid, broker, rules, reason):
            return "closed"
        if history_error:
            return f"position_history_incomplete:{history_error}"
        return "exit_pending" if position.pending_exit else "open"
    except MARKET_ERRORS as error:
        return f"position_data_unavailable:{type(error).__name__}"


def forward(exchange, portfolio: Portfolio, policy: Policy) -> dict:
    cutoff = now_ms()
    close = (cutoff - EVALUATION_DELAY_MS) // BAR * BAR
    if portfolio.position is None and close <= portfolio.last_scan:
        portfolio.last_poll = {"at_ms": cutoff, "status": "flat"}
        return {"status": "already_scanned", "close_ms": close}

    exchange.load_markets(reload=close > portfolio.last_scan)
    broker = PaperBroker(policy.fee, policy.slippage_bps)
    managed = monitor(exchange, portfolio, policy, broker, cutoff)
    portfolio.last_poll = {"at_ms": now_ms(), "status": managed}
    if ":" in managed:
        portfolio.count(managed)
    portfolio.observe(cutoff)
    if close <= portfolio.last_scan:
        return {"status": managed, "close_ms": close}

    try:
        universe, counts = shortlist(exchange, policy, portfolio.equity)
    except MARKET_ERRORS as error:
        return {"status": "scan_retry", "reason": type(error).__name__, "close_ms": close}
    selected = rotation(universe, close, policy.scan_size)
    setups = []
    errors = {}
    observed = 0
    for info in selected:
        try:
            rows = candles_at(exchange, info.symbol, "4h", WARMUP + 4, close)[-WARMUP:]
            valid_window(rows, "4h", close)
            if len(rows) < WARMUP:
                raise FeedError("Historique de signal trop court")
            observed += 1
            signal = signal_for(rows)
            if signal:
                setups.append((signal, info, number(rows[-1][4])))
        except MARKET_ERRORS as error:
            errors[info.symbol] = type(error).__name__

    # Si toutes les lectures ont échoué, garder cette clôture éligible au prochain essai.
    if selected and observed == 0:
        return {"status": "scan_retry", "data_errors": errors, "close_ms": close}

    try:
        btc = number(exchange.fetch_ticker("BTC/EUR")["bid"])
    except MARKET_ERRORS:
        btc = None
    setups.sort(key=lambda item: (-item[0].strength, item[1].symbol))
    if portfolio.position is None and managed == "flat":
        for signal, info, signal_close in setups:
            try:
                bids, asks = book(exchange, info.symbol)
                price = asks[0][0]
                at = now_ms()
                if at >= close + BAR:
                    portfolio.count("signal_expired")
                    break
                if price - signal_close > signal.atr or spread(bids[0][0], price) > policy.max_spread:
                    portfolio.count("execution_spread_or_price_drift")
                    continue
                next_bar = (at + MONITOR_BAR - 1) // MONITOR_BAR * MONITOR_BAR
                if try_entry(portfolio, policy, broker, info, signal, price, at, next_bar, bids, asks):
                    portfolio.mark_or_exit(at, bids[0][0], broker, info.constraints)
                    break
            except MARKET_ERRORS as error:
                errors[info.symbol] = type(error).__name__

    portfolio.observe(now_ms(), btc)
    portfolio.last_scan = close
    portfolio.scans += 1
    portfolio.evaluated_pairs += observed
    for signal, _, _ in setups:
        portfolio.setups[signal.name] = portfolio.setups.get(signal.name, 0) + 1
    portfolio.scan = {
        "status": managed if managed != "flat" else ("opened" if portfolio.position else "flat"),
        "close_ms": close, "universe": dict(counts),
        "observed": observed, "symbols": [info.symbol for info in selected],
        "signals": [{"symbol": info.symbol, "setup": signal.name} for signal, info, _ in setups],
        "data_errors": errors,
    }
    return portfolio.scan


def backtest(exchange, portfolio: Portfolio, policy: Policy, symbols: tuple[str, ...], days: int) -> dict:
    close = now_ms() // BAR * BAR
    start = close - days * DAY
    broker = PaperBroker(policy.fee, policy.slippage_bps)
    exchange.load_markets()
    histories = {}
    excluded = {}
    markets = {}
    for symbol in dict.fromkeys((*symbols, "BTC/EUR")):
        try:
            info = spot_eur(exchange, symbol)
            rows = candles_at(exchange, symbol, "4h", 720, close)
            begin = start - WARMUP * BAR
            rows = valid_window([row for row in rows if row[0] >= begin], "4h", close)
            if rows[0][0] != begin:
                raise FeedError("Couverture historique partielle")
            histories[symbol] = rows
            markets[symbol] = info
        except MARKET_ERRORS as error:
            excluded[symbol] = type(error).__name__
    universe = tuple(sorted(set(symbols) & histories.keys()))
    if not universe:
        raise FeedError("Aucune paire ne couvre la fenêtre de rejeu")

    counters = Counter()
    btc = histories.get("BTC/EUR")
    first_btc = number(btc[WARMUP][1]) if btc else None
    portfolio.observe(start, first_btc)
    half_spread = policy.max_spread / 2
    for index in range(WARMUP, WARMUP + days * 6):
        at = start + (index - WARMUP) * BAR
        had_position = portfolio.position is not None
        if not had_position:
            candidates = []
            for symbol in universe:
                before = histories[symbol][index - WARMUP:index]
                # Volumes connus à la clôture du signal. Le spread historique est une hypothèse.
                volume = sum((number(row[4]) * number(row[5]) for row in before[-6:]), D(0))
                if volume < policy.min_volume:
                    counters["volume"] += 1
                    continue
                signal = signal_for(before)
                if signal:
                    counters["signal"] += 1
                    candidates.append((signal, symbol, number(before[-1][4])))
            candidates.sort(key=lambda item: (-item[0].strength, item[1]))
            for signal, symbol, previous_close in candidates:
                ask = number(histories[symbol][index][1]) * (1 + half_spread)
                if ask - previous_close > signal.atr:
                    portfolio.count("execution_spread_or_price_drift")
                    continue
                if try_entry(portfolio, policy, broker, markets[symbol], signal, ask, at, at):
                    break

        if position := portfolio.position:
            manage_bar(portfolio, policy, broker, markets[position.symbol].constraints,
                       histories[position.symbol][index], at + BAR)

        portfolio.observe(at + BAR, number(btc[index][4]) * (1 - half_spread) if btc else None)
    return {
        "start_ms": start, "end_ms": close, "days": days, "symbols": universe,
        "excluded": excluded, "counts": dict(counters),
        "assumed_spread_pct": policy.max_spread * Decimal(100),
        **portfolio.summary(policy),
    }
