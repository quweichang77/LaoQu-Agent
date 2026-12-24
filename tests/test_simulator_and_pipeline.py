from laoqu_agent.config import TradingConfig
from laoqu_agent.cost_monitor import estimate_monthly_cost
from laoqu_agent.evolution import GeneticOptimizer
from laoqu_agent.pipeline import fitness_from_genome, run_pipeline
from laoqu_agent.simulator import TuitionSimulator


def test_simulator_is_deterministic():
    a = TuitionSimulator(TradingConfig()).run(steps=25)
    b = TuitionSimulator(TradingConfig()).run(steps=25)
    assert a == b
    assert a.executed + a.blocked_by_committee + a.blocked_by_iron_law == a.proposals


def test_pipeline_report_and_audit_integrity(tmp_path):
    report = run_pipeline(
        steps=20, generations=2, silent=True, audit_path=tmp_path / "audit.jsonl"
    )
    assert report["mode"] == "paper"
    assert report["audit_verified"] is True
    assert "evolution" in report
    assert report["simulation"]["failure_samples"] >= 0


def test_cost_monitor():
    report = estimate_monthly_cost(["deepseek-v3", "auto-pro"])
    assert report.allowed_models == ["deepseek-v3"]
    assert report.blocked_models == ["auto-pro"]
    assert report.saved_monthly_usd > 0


def test_genetic_optimizer_respects_iron_law():
    cfg = TradingConfig()
    opt = GeneticOptimizer(cfg, lambda g: fitness_from_genome(g, cfg, steps=10))
    best, score, history = opt.evolve(generations=2, population_size=4, elites=2)
    assert len(history) == 2
    assert best.stop_loss_pct >= cfg.min_stop_loss_pct
    assert best.position_pct <= cfg.max_position_pct
