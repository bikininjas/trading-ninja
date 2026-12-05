
from datetime import datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace

import pytest

from app import kraken_desk
from app.engine.risk_gate import RiskDecision


def test_available_eur_excludes_reserved_funds_and_used_credit():
    total, free = kraken_desk.available_eur({
        "ZEUR": {"balance": "9.37", "hold_trade": "2.5", "credit": "10", "credit_used": "1"},
    })
    assert (total, free) == (D("9.37"), D("5.87"))


@pytest.mark.asyncio
async def test_real_worker_refuses_to_start_without_confirmation(monkeypatch):
    monkeypatch.delenv("I_UNDERSTAND_REAL_MONEY", raising=False)
    with pytest.raises(ValueError, match="Confirmation"):
        await kraken_desk.operate("serve")


@pytest.mark.asyncio
async def test_detached_entry_checks_latest_selection_and_depth(monkeypatch):
    now = datetime.now(timezone.utc)
    state = SimpleNamespace(symbol="DOT/EUR", snapshot=SimpleNamespace(price=D("1"), atr_14_h4=D(".02")),
                            info=SimpleNamespace(constraints=SimpleNamespace(min_notional=D(".45"))))
    fresh = SimpleNamespace(price=D("1"), now=now)
    decision = RiskDecision(approved=True, amount=D("4"), stop_loss_price=D(".96"))
    client = kraken_desk.KrakenSignals(None)
    monkeypatch.setattr(kraken_desk, "symbols", lambda: ("DOT/EUR",))
    monkeypatch.setattr(kraken_desk, "book", lambda *_: ([(D(".998"), D("9"))], [(D("1.0001"), D("9"))]))
    assert await client.entry_allowed(state, decision, fresh)

    monkeypatch.setattr(kraken_desk, "book", lambda *_: ([(D(".998"), D("9"))], [(D("1.0001"), D("1"))]))
    assert not await client.entry_allowed(state, decision, fresh)

    monkeypatch.setattr(kraken_desk, "symbols", lambda: ("BTC/EUR",))
    assert not await client.entry_allowed(state, decision, fresh)

def test_private_nonce_survives_timeout_and_is_shared_between_clients(tmp_path):
    class Exchange:
        def request(self, name, api):
            if name == "timeout":
                self.incrementing_nonce()
                raise TimeoutError
            return self.incrementing_nonce() if api == ["private"] else "public"

    path = tmp_path / "nonce.sqlite3"
    first = kraken_desk.serialize_private_requests(Exchange(), path)
    second = kraken_desk.serialize_private_requests(Exchange(), path)
    public = first.request("Time", ["public"])
    before = first.request("Balance", ["private"])
    with pytest.raises(TimeoutError):
        first.request("timeout", ["private"])
    after = second.request("Balance", ["private"])
    assert public == "public"
    assert after >= before + 2

def test_diversification_covers_three_volume_bands_and_respects_the_cap():
    market = {
        f"COIN{i}/EUR": {"quoteVolume": 20_000 + i, "bid": "1", "ask": "1.001"}
        for i in range(60)
    }
    selected = kraken_desk.diversify(market, market, ("COIN59/EUR",))
    assert len(selected) == 24 and len(set(selected)) == 24
    assert selected[0] == "COIN59/EUR"
    assert {int(symbol.removeprefix("COIN").split("/")[0]) // 20 for symbol in selected} == {0, 1, 2}
    assert kraken_desk.diversify(market, market, selected) == selected
