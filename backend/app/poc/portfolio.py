
"""Portefeuille PAPER, rapport et stockage atomique du journal local."""

import json
import sqlite3
from collections import Counter
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path

from app.engine.risk_gate import AccountState, ExchangeConstraints, RiskDecision
from app.execution.paper import PaperBroker
from app.poc.strategy import BAR, D, Policy, STRATEGY_VERSION

DAY = 6 * BAR


@dataclass
class Position:
    symbol: str
    setup: str
    opened_at: int
    next_bar: int
    amount: D
    entry_price: D
    entry_fee: D
    cost: D
    stop: D
    target: D
    mark: D
    marked_at: int = 0
    pending_exit: str | None = None


@dataclass
class Portfolio:
    initial_cash: D
    cash: D
    peak: D
    position: Position | None = None
    last_scan: int = 0
    scan: dict = field(default_factory=dict)
    last_poll: dict = field(default_factory=dict)
    scans: int = 0
    evaluated_pairs: int = 0
    setups: dict[str, int] = field(default_factory=dict)
    reasons: dict = field(default_factory=dict)
    trades: list[dict] = field(default_factory=list)
    points: dict[int, D] = field(default_factory=dict)
    max_drawdown: D = D(0)
    btc_start: D | None = None
    btc_last: D | None = None

    @classmethod
    def new(cls, cash: D):
        if not cash.is_finite() or not 0 < cash <= D("9.37"):
            raise ValueError("Le capital initial doit être positif et plafonné à 9,37 EUR")
        return cls(cash, cash, cash)

    @property
    def equity(self) -> D:
        return self.cash + (self.position.mark if self.position else D(0))

    def account(self, at: int) -> AccountState:
        equity = self.equity

        def drawdown(peak):
            return 1 - equity / max(peak, equity) if equity > 0 else D(1)

        def window_peak(duration):
            return max((value for time, value in self.points.items() if time >= at - duration), default=equity)

        losses = 0
        for trade in reversed(self.trades):
            if D(trade["pnl"]) >= 0:
                break
            losses += 1
        return AccountState(
            equity_quote=equity, free_quote=self.cash,
            open_position_symbols=(self.position.symbol,) if self.position else (),
            daily_drawdown_pct=drawdown(window_peak(DAY)),
            weekly_drawdown_pct=drawdown(window_peak(7 * DAY)),
            drawdown_from_hwm_pct=drawdown(self.peak),
            consecutive_losses=losses,
            orders_last_hour=sum(
                (trade["opened_at"] > at - 3_600_000) + (trade["closed_at"] > at - 3_600_000)
                for trade in self.trades
            ),
        )

    def count(self, reason: str) -> None:
        self.reasons[reason] = self.reasons.get(reason, 0) + 1

    def observe(self, at: int, btc: D | None = None) -> None:
        if btc is not None and btc > 0:
            if self.btc_start is None:
                self.btc_start = btc
            self.btc_last = btc
        equity = self.equity
        self.peak = max(self.peak, equity)
        self.max_drawdown = max(self.max_drawdown, 1 - equity / self.peak)
        bucket = at // BAR * BAR
        self.points[bucket] = max(equity, self.points.get(bucket, equity))

    def open(self, symbol: str, setup: str, at: int, next_bar: int, price: D,
             decision: RiskDecision, rules: ExchangeConstraints, broker: PaperBroker) -> bool:
        if self.position is not None:
            raise RuntimeError("Une position est déjà ouverte")
        fill = broker.entry(decision, price)
        cost = fill.notional_quote + fill.fee_quote
        stop, target = decision.stop_loss_price, decision.take_profit_price
        if stop is None or target is None or not 0 < stop < fill.price < target:
            self.count("invalid_exit_levels")
            return False
        if broker.exit(fill.amount, stop).notional_quote < rules.min_notional:
            self.count("stop_notional_below_kraken_minimum")
            return False
        if cost > self.cash:
            self.count("cash_after_cost")
            return False

        self.cash -= cost
        exit_now = broker.exit(fill.amount, price)
        self.position = Position(
            symbol, setup, at, next_bar, fill.amount, fill.price, fill.fee_quote, cost,
            stop, target, exit_now.notional_quote - exit_now.fee_quote, marked_at=at,
        )
        self.count("entry")
        return True

    def mark_or_exit(self, at: int, price: D, broker: PaperBroker,
                     rules: ExchangeConstraints, reason: str | None = None) -> bool:
        position = self.position
        if position is None:
            return False
        fill = broker.exit(position.amount, price)
        proceeds = fill.notional_quote - fill.fee_quote
        position.mark = proceeds
        position.marked_at = at
        if reason is None:
            return False
        if fill.amount < rules.min_amount or fill.notional_quote < rules.min_notional:
            position.pending_exit = reason
            self.count("exit_below_kraken_minimum")
            return False
        self.cash += proceeds
        self.trades.append({
            "symbol": position.symbol, "setup": position.setup, "reason": reason,
            "opened_at": position.opened_at, "closed_at": at,
            "amount": str(position.amount), "entry_price": str(position.entry_price),
            "exit_price": str(fill.price), "pnl": str(proceeds - position.cost),
            "fee": str(position.entry_fee + fill.fee_quote),
        })
        self.position = None
        return True

    def summary(self, policy: Policy) -> dict:
        pnls = [D(trade["pnl"]) for trade in self.trades]
        fees = sum((D(trade["fee"]) for trade in self.trades), D(0))
        result = {
            "initial_eur": self.initial_cash, "cash_eur": self.cash, "equity_eur": self.equity,
            "net_eur": self.equity - self.initial_cash,
            "return_pct": (self.equity / self.initial_cash - 1) * 100,
            "drawdown_max_pct": self.max_drawdown * 100,
            "closed_trades": len(pnls), "winners": sum(pnl > 0 for pnl in pnls),
            "profit_factor": (sum(p for p in pnls if p > 0) / -sum(p for p in pnls if p < 0)
                              if any(p < 0 for p in pnls) else None),
            "fees_paid_eur": fees + (self.position.entry_fee if self.position else D(0)),
            "reasons": self.reasons, "last_scan": self.scan, "last_poll": self.last_poll,
            "scans": self.scans, "evaluated_pairs": self.evaluated_pairs, "setups": self.setups,
            "open_position": asdict(self.position) if self.position else None,
            "last_trades": self.trades[-10:],
            "first_mark_ms": min(self.points, default=None), "last_mark_ms": max(self.points, default=None),
        }
        if self.btc_start and self.btc_last:
            broker = PaperBroker(policy.fee, policy.slippage_bps)
            buy_price = self.btc_start * (1 + policy.slippage) * (1 + policy.fee)
            btc = broker.exit(self.initial_cash / buy_price, self.btc_last)
            result["btc_buy_hold_return_pct"] = (
                (btc.notional_quote - btc.fee_quote) / self.initial_cash - 1
            ) * 100
        return result

    @classmethod
    def decode(cls, encoded: str):
        data = json.loads(encoded)
        for name in ("initial_cash", "cash", "peak", "max_drawdown", "btc_start", "btc_last"):
            if data[name] is not None:
                data[name] = D(data[name])
        data["points"] = {int(key): D(value) for key, value in data["points"].items()}
        if "scans" not in data and data["scan"]:
            data["scans"] = 1
            data["evaluated_pairs"] = data["scan"]["observed"]
            data["setups"] = dict(Counter(item["setup"] for item in data["scan"]["signals"]))
        if data["position"]:
            position = data["position"]
            for name in ("amount", "entry_price", "entry_fee", "cost", "stop", "target", "mark"):
                position[name] = D(position[name])
            data["position"] = Position(**position)
        return cls(**data)


def _policy(encoded: str) -> Policy:
    data = json.loads(encoded)
    for name in ("min_volume", "max_spread", "risk_pct", "exposure", "fee"):
        data[name] = D(data[name])
    return Policy(**data)


def _read(connection) -> tuple[Policy, Portfolio] | None:
    row = connection.execute("SELECT version, policy, body FROM run WHERE id=1").fetchone()
    if row is None:
        return None
    version, policy, body = row
    if version != STRATEGY_VERSION:
        raise ValueError("Version de stratégie différente. Choisir un autre journal.")
    return _policy(policy), Portfolio.decode(body)


@contextmanager
def journal(path: Path, policy: Policy, initial: D | None):
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=1)
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "CREATE TABLE IF NOT EXISTS run(id INTEGER PRIMARY KEY, version INTEGER, policy TEXT, body TEXT)"
            )
            previous = _read(connection)
            if previous is None:
                if initial is None:
                    raise ValueError("Capital initial manquant pour ce nouveau journal")
                portfolio = Portfolio.new(initial)
            else:
                stored_policy, portfolio = previous
                if stored_policy != policy:
                    raise ValueError("Politique du journal différente. Choisir un autre journal.")
                if initial is not None and initial != portfolio.initial_cash:
                    raise ValueError("Le capital initial du journal est déjà fixé")
            yield portfolio
            connection.execute(
                "INSERT OR REPLACE INTO run VALUES (1, ?, ?, ?)",
                (STRATEGY_VERSION, json.dumps(asdict(policy), default=str),
                 json.dumps(asdict(portfolio), default=str)),
            )
    finally:
        connection.close()


def read_journal(path: Path) -> tuple[Policy, Portfolio]:
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        previous = _read(connection)
    if previous is None:
        raise ValueError("Le journal ne contient aucun cycle")
    return previous
