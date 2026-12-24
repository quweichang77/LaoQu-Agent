import pytest

from laoqu_agent.audit import AuditLog
from laoqu_agent.config import TradingConfig
from laoqu_agent.iron_law import HUMAN_EXECUTION_GATE, IronLawEngine, IronLawViolation


def test_config_is_frozen_and_paper_only():
    cfg = TradingConfig()
    with pytest.raises(Exception):
        cfg.max_leverage = 3.0  # type: ignore[misc]
    with pytest.raises(ValueError):
        TradingConfig(mode="live")
    with pytest.raises(ValueError):
        TradingConfig(max_leverage=3.0)


def test_human_gate_blocks_forbidden_capabilities():
    cfg = TradingConfig()
    gate = HUMAN_EXECUTION_GATE(cfg)
    for capability in cfg.forbidden_capabilities:
        assert not gate.request_execution(capability, human_approved=True).allowed
    assert not gate.request_execution("paper_signal", human_approved=False).allowed
    assert gate.request_execution("paper_signal", human_approved=True).allowed


def test_iron_law_blocks_leverage_bypass_and_weakened_stop_loss():
    engine = IronLawEngine(TradingConfig())
    allowed, reasons = engine.evaluate({"leverage": 3.0, "stop_loss_pct": 0.001}, human_approved=True)
    assert not allowed
    assert any("leverage" in r for r in reasons)
    assert any("stop-loss" in r for r in reasons)


def test_iron_law_detects_fingerprint_drift():
    engine = IronLawEngine(TradingConfig())
    with pytest.raises(IronLawViolation):
        engine.assert_no_drift("0" * 64)


def test_audit_log_hash_chain_detects_tampering(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path)
    log.append("test", "unit", value=1)
    log.append("test", "unit", value=2)
    assert log.verify()
    assert AuditLog(path).verify()

    raw = path.read_text(encoding="utf-8").splitlines()
    import json

    first = json.loads(raw[0])
    first["payload"]["value"] = 999
    path.write_text(json.dumps(first) + "\n" + raw[1], encoding="utf-8")
    assert not AuditLog(path).verify()
