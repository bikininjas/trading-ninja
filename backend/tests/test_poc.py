
from dataclasses import replace

import pytest

from app.engine.risk_gate import ExchangeConstraints
from app.execution.paper import PaperBroker
from app.poc import engine, market
from app.poc.portfolio import Portfolio, journal, read_journal
from app.poc.strategy import BAR, D, WARMUP, Policy, signal_for

SYMBOL = "NANOCOIN/EUR"
START = BAR * 100_000
RULES = ExchangeConstraints(D("0.001"), D("0.1"), D("0.45"), D("0.0001"))


def breakout(close):
    rows = [[close - (WARMUP - index) * BAR, "1", "1.01", "0.99", "1", "10000"]
            for index in range(WARMUP)]
    rows[-1][1:5] = ["1", "1.027", "0.99", "1.018"]
    return rows


class Market:
    def __init__(self):
        self.markets = {
            SYMBOL: {
                "id": "NANOCOINEUR", "symbol": SYMBOL, "base": "NANOCOIN",
                "quote": "EUR", "spot": True, "active": True, "type": "spot",
                "info": {"status": "online"},
                "precision": {"amount": "0.001", "price": "0.0001"},
                "limits": {"amount": {"min": "0.1"}, "cost": {"min": "0.45"}},
            }
        }
        self.bars = breakout(START) + [[START, "1", "1.20", "0.70", "0.80", "10000"]]
        self.monitor_bars = []
        self.bid = "1.017"

    def load_markets(self, reload=False):
        return self.markets

    def market(self, symbol):
        return self.markets[symbol]

    def fetch_tickers(self):
        return {SYMBOL: {"bid": self.bid, "ask": "1.018", "quoteVolume": "30000"}}

    def fetch_ticker(self, symbol):
        return {"bid": "20000"}

    def fetch_ohlcv(self, symbol, timeframe, limit):
        rows = self.bars if timeframe == "4h" else self.monitor_bars
        return rows[-limit:]

    def fetch_order_book(self, symbol, limit):
        return {"bids": [[self.bid, "100"]], "asks": [["1.018", "100"]]}


def test_signal_accepts_breakout_on_closed_window_and_rejects_missing_bar():
    candles = breakout(START)
    signal = signal_for(candles)
    assert signal.name == "BREAKOUT_H4"
    assert signal_for(candles[:20] + candles[21:]) is None


def test_dynamic_universe_accepts_small_pair_and_rejects_wide_spread():
    exchange = Market()
    policy = Policy()
    chosen, counts = market.shortlist(exchange, policy, D("9.37"))
    assert [info.symbol for info in chosen] == [SYMBOL]
    assert counts["eligible"] == 1
    exchange.bid = "1.00"
    chosen, counts = market.shortlist(exchange, policy, D("9.37"))
    assert chosen == []
    assert counts["spread"] == 1


def test_open_uses_gateway_and_refuses_unfundable_minimum():
    portfolio = Portfolio.new(D("9.37"))
    policy = Policy()
    broker = PaperBroker(policy.fee)
    info = market.spot_eur(Market(), SYMBOL)
    info = replace(info, constraints=replace(RULES, min_amount=D("10")))
    assert not engine.try_entry(portfolio, policy, broker, info, signal_for(breakout(START)),
                                D("1.018"), START, START)
    assert portfolio.cash == D("9.37")
    assert portfolio.reasons == {"SIZING_BELOW_EXCHANGE_MINIMUM": 1}


def test_journal_restarts_idempotently_and_manages_stop_after_gap(tmp_path, monkeypatch):
    state = tmp_path / "poc.sqlite3"
    policy = Policy()
    exchange = Market()
    now = START + 61_000
    monkeypatch.setattr(engine, "now_ms", lambda: now)
    with journal(state, policy, D("9.37")) as portfolio:
        assert engine.forward(exchange, portfolio, policy)["status"] == "opened"
        cursor = portfolio.position.next_bar
        assert portfolio.position.symbol == SYMBOL
        assert portfolio.cash + portfolio.position.cost == D("9.37")

    now = cursor + engine.MONITOR_BAR + 1
    exchange.monitor_bars = [[cursor, "0.89", "1.20", "0.88", "0.91", "10000"]]
    with journal(state, policy, None) as portfolio:
        assert engine.forward(exchange, portfolio, policy)["status"] == "closed"
        assert portfolio.position is None
        assert portfolio.trades[0]["reason"] == "STOP_LOSS"
        assert D(portfolio.trades[0]["exit_price"]) < D("0.89")

    with journal(state, policy, None) as portfolio:
        assert engine.forward(exchange, portfolio, policy)["status"] == "already_scanned"
    _, saved = read_journal(state)
    assert len(saved.trades) == 1
    assert saved.reasons["entry"] == 1


def test_journal_rolls_back_whole_cycle_and_freezes_policy(tmp_path):
    path = tmp_path / "poc.sqlite3"
    policy = Policy()
    with journal(path, policy, D("9.37")) as portfolio:
        portfolio.count("before")
    with pytest.raises(RuntimeError, match="interrompu"):
        with journal(path, policy, None) as portfolio:
            portfolio.cash = D("0")
            raise RuntimeError("interrompu")
    assert read_journal(path)[1].cash == D("9.37")
    with pytest.raises(ValueError, match="Politique"):
        with journal(path, replace(policy, risk_pct=D("0.04")), None):
            pass


def test_backtest_enters_at_next_open_and_stop_wins_intrabar_tie(monkeypatch):
    exchange = Market()
    exchange.bars[WARMUP][1:5] = ["1.021", "1.25", "0.80", "1.02"]
    for index in range(1, 6):
        exchange.bars.append([START + index * BAR, "1.02", "1.03", "1.01", "1.02", "10000"])
    monkeypatch.setattr(engine, "now_ms", lambda: START + 6 * BAR)
    policy = Policy()
    result = engine.backtest(exchange, Portfolio.new(D("9.37")), policy, (SYMBOL,), 1)
    first = result["last_trades"][0]
    assert first["opened_at"] == START
    assert D(first["entry_price"]) == D("1.021") * (1 + policy.max_spread / 2) * (1 + policy.slippage)
    assert first["reason"] == "STOP_LOSS"


def test_exit_below_minimum_stays_pending_until_sellable():
    portfolio = Portfolio.new(D("9.37"))
    policy = Policy()
    broker = PaperBroker(policy.fee)
    info = market.spot_eur(Market(), SYMBOL)
    assert engine.try_entry(portfolio, policy, broker, info, signal_for(breakout(START)),
                            D("1.018"), START, START)
    assert not portfolio.mark_or_exit(START + BAR, D("0.01"), broker, RULES, "STOP_LOSS")
    assert portfolio.position.pending_exit == "STOP_LOSS"
    recovery = [START + BAR, "0.50", "0.51", "0.49", "0.50"]
    assert engine.manage_bar(portfolio, policy, broker, RULES, recovery, START + 2 * BAR)
    assert portfolio.trades[0]["reason"] == "STOP_LOSS"
