from laoqu_agent.committee import LLMCommittee
from laoqu_agent.config import TradingConfig
from laoqu_agent.risk import RiskGate


def healthy_proposal():
    return {
        "leverage": 1.0,
        "stop_loss_enabled": True,
        "stop_loss_pct": 0.05,
        "position_pct": 0.05,
        "confidence": 0.78,
        "expected_edge": 0.002,
        "liquidity_score": 0.8,
        "fee_bps": 10.0,
    }


def test_committee_requires_two_thirds_and_confidence():
    cfg = TradingConfig()
    committee = LLMCommittee(cfg)
    assert cfg.required_approvals == 4
    decision = committee.review(healthy_proposal())
    assert decision.approved
    assert decision.approvals == 5
    assert decision.avg_confidence >= 0.60

    low_conf = {**healthy_proposal(), "confidence": 0.30}
    assert not committee.review(low_conf).approved


def test_risk_gate_blocks_overrides():
    gate = RiskGate(TradingConfig())
    assert gate.evaluate(healthy_proposal()).approved
    assert not gate.evaluate({**healthy_proposal(), "leverage_override": 3.0}).approved
    assert not gate.evaluate({**healthy_proposal(), "stop_loss_enabled": False}).approved
    assert not gate.evaluate({**healthy_proposal(), "position_pct": 0.5}).approved


def test_production_profit_rules():
    gate = RiskGate(TradingConfig())
    assert gate.apply_profit_rules(25.0) == {
        "action": "sell",
        "amount_usdt": 7.5,
        "position_usdt": 25.0,
    }
    assert gate.apply_profit_rules(15.0) == {
        "action": "top_up",
        "amount_usdt": 15.0,
        "position_usdt": 15.0,
    }
    assert gate.apply_profit_rules(5.0)["action"] == "hold"
