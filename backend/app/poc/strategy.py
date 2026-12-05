
"""Signaux H4 et politique de risque partagés par le suivi et le rejeu."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from functools import cached_property

from app.engine.risk_gate import (
    AccountState, Action, ExchangeConstraints, MarketRegime, MarketSnapshot,
    RiskConfig, RiskDecision, TradeIntent, evaluate,
)
from app.market.feed import TIMEFRAME_MS, atr, ema

D = Decimal
BAR = TIMEFRAME_MS["4h"]
WARMUP = 72
EVALUATION_DELAY_MS = 60_000
STRATEGY_VERSION = 1


@dataclass(frozen=True)
class Policy:
    min_volume: Decimal = D("20000")
    max_spread: Decimal = D("0.006")
    scan_size: int = 24
    risk_pct: Decimal = D("0.03")
    exposure: Decimal = D("0.80")
    fee: Decimal = D("0.008")
    slippage_bps: int = 5
    max_hold_bars: int = 42

    def __post_init__(self):
        if not (0 < self.risk_pct <= D("0.05") and 0 < self.exposure <= D("0.95")
                and 0 <= self.fee <= D("0.05") and 0 <= self.slippage_bps <= 100
                and self.min_volume > 0 and 0 < self.max_spread <= D("0.02")
                and 1 <= self.scan_size <= 100 and 1 <= self.max_hold_bars <= 180):
            raise ValueError("Politique du PoC hors bornes")

    @cached_property
    def risk(self) -> RiskConfig:
        return RiskConfig(
            risk_per_trade_pct=self.risk_pct,
            max_notional_pct=self.exposure,
            max_position_notional_quote=D("10"),
            small_account_full_allocation=self.exposure > D("0.50"),
            small_account_max_risk_pct=self.risk_pct,
            fee_buffer_pct=self.fee + self.slippage,
            cost_aware=True,
            execution_fee_pct=self.fee,
            execution_slippage_pct=self.slippage,
            macro_ema_period=50,
            trend_buffer_pct=D(0),
            stop_atr_multiple=D(2),
            take_profit_r_multiple=D(3),
            min_net_reward_to_risk=D("1.15"),
            max_daily_drawdown_pct=D("0.06"),
            max_weekly_drawdown_pct=D("0.10"),
            max_drawdown_from_hwm_pct=D("0.15"),
        )

    @property
    def slippage(self) -> Decimal:
        return D(self.slippage_bps) / 10_000


@dataclass(frozen=True)
class Signal:
    name: str
    strength: Decimal
    slow_ema: Decimal
    atr: Decimal
    last_return_atr: Decimal


def signal_for(candles: list[list]) -> Signal | None:
    bars = candles[-WARMUP:]
    if len(bars) != WARMUP or any(b[0] - a[0] != BAR for a, b in zip(bars, bars[1:])):
        return None

    closes = [D(str(row[4])) for row in bars]
    price = closes[-1]
    low = D(str(bars[-1][3]))
    open_price = D(str(bars[-1][1]))
    fast, slow = ema(closes, 20), ema(closes, 50)
    vol = atr(bars)
    if vol <= 0 or price <= slow or price <= open_price:
        return None

    high = max(D(str(row[2])) for row in bars[-19:-1])
    extension = (price - fast) / vol
    if price > high and extension <= D("3.5"):
        name = "BREAKOUT_H4"
    elif low <= fast < price and price > closes[-2] and extension <= D("1.5"):
        name = "REBOUND_H4"
    else:
        return None
    return Signal(name, (price - open_price) / vol, slow, vol, (price - open_price) / vol)


def approve(symbol: str, signal: Signal, entry_price: Decimal, at: int,
            account: AccountState, rules: ExchangeConstraints, policy: Policy) -> RiskDecision:
    now = datetime.fromtimestamp(at / 1000, tz=timezone.utc)
    snapshot = MarketSnapshot(
        symbol=symbol, price=entry_price, ema_200_h4=D(0), atr_14_h4=signal.atr,
        # Dans ce moteur H4 autonome, le filtre de chute reçoit la variation de la H4 du signal.
        last_closed_h1_return_atr=signal.last_return_atr, tick_at=now, now=now,
        ema_50_h4=signal.slow_ema,
    )
    intent = TradeIntent(Action.BUY, 1.0, MarketRegime.TRENDING_UP, signal.name)
    return evaluate(intent, snapshot, account, rules, policy.risk)
