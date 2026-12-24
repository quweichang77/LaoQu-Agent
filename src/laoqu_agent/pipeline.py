"""Main paper-only orchestration pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .audit import AuditLog
from .committee import LLMCommittee, RuleBasedReviewer
from .config import MODEL_BLACKLIST, MODEL_WHITELIST, TradingConfig
from .cost_monitor import estimate_monthly_cost
from .evolution import GeneticOptimizer, Genome
from .simulator import TuitionSimulator


def fitness_from_genome(
    genome: Genome, config: TradingConfig, steps: int = 30
) -> float:
    """Fitness = paper equity gain - tuition penalty, with GA genome applied."""
    tuned = TradingConfig(
        mode=config.mode,
        max_leverage=config.max_leverage,
        min_stop_loss_pct=max(config.min_stop_loss_pct, genome.stop_loss_pct),
        max_position_pct=min(config.max_position_pct, max(0.01, genome.position_pct)),
        committee_size=config.committee_size,
        committee_approval_ratio=config.committee_approval_ratio,
        committee_confidence_threshold=config.committee_confidence_threshold,
        take_profit_usdt=config.take_profit_usdt,
        take_profit_sell_ratio=config.take_profit_sell_ratio,
        top_up_usdt=config.top_up_usdt,
        top_up_target_usdt=config.top_up_target_usdt,
        tuition_budget_usdt=config.tuition_budget_usdt,
        seed=config.seed,
    )
    reviewers = [
        RuleBasedReviewer("risk_expert", "risk"),
        RuleBasedReviewer("liquidity_expert", "liquidity"),
        RuleBasedReviewer("cost_expert", "cost"),
        RuleBasedReviewer("trend_expert", "trend"),
        RuleBasedReviewer("governance_expert", "governance"),
    ]

    class BiasedSimulator(TuitionSimulator):
        def generate_proposal(self, rng, price):
            proposal = super().generate_proposal(rng, price)
            proposal["expected_edge"] = round(
                proposal["expected_edge"] + genome.expected_edge_bias, 5
            )
            proposal["confidence"] = min(
                1.0, max(0.0, proposal["confidence"] + genome.confidence_bias)
            )
            return proposal

    sim = BiasedSimulator(tuned, committee=LLMCommittee(tuned, reviewers))
    report = sim.run(steps=steps)
    gain = report.final_equity_usdt - 1000.0
    return gain - 0.05 * report.tuition_spent_usdt


def run_pipeline(
    *,
    steps: int = 40,
    generations: int = 0,
    silent: bool = False,
    auto_confirm: bool = False,
    audit_path: str | Path | None = None,
    config: TradingConfig | None = None,
) -> dict[str, Any]:
    """Run one complete paper-only cycle and return a JSON-serialisable report."""
    config = config or TradingConfig()
    audit = AuditLog(audit_path)
    audit.append(
        "pipeline_start",
        "pipeline",
        mode=config.mode,
        silent=silent,
        auto_confirm=auto_confirm,
        fingerprint=config.fingerprint(),
    )

    simulator = TuitionSimulator(config, audit=audit)
    sim_report = simulator.run(steps=steps)
    cost = estimate_monthly_cost(sorted(MODEL_WHITELIST | MODEL_BLACKLIST))

    result: dict[str, Any] = {
        "mode": config.mode,
        "iron_law_fingerprint": config.fingerprint(),
        "simulation": {
            "steps": sim_report.steps,
            "executed": sim_report.executed,
            "blocked_by_committee": sim_report.blocked_by_committee,
            "blocked_by_iron_law": sim_report.blocked_by_iron_law,
            "final_equity_usdt": sim_report.final_equity_usdt,
            "tuition_spent_usdt": sim_report.tuition_spent_usdt,
            "profit_rule_actions": sim_report.profit_rule_actions,
            "failure_samples": len(sim_report.failure_samples),
        },
        "cost_monitor": {
            "allowed_models": cost.allowed_models,
            "blocked_models": cost.blocked_models,
            "estimated_monthly_usd": cost.estimated_monthly_usd,
            "saved_monthly_usd": cost.saved_monthly_usd,
        },
        "audit_verified": audit.verify(),
    }

    if generations > 0:
        optimizer = GeneticOptimizer(
            config, lambda g: fitness_from_genome(g, config, steps=min(steps, 30))
        )
        best, score, history = optimizer.evolve(generations=generations)
        result["evolution"] = {
            "best_genome": best.as_dict(),
            "best_fitness": score,
            "history": history,
        }
        audit.append("evolution_complete", "GeneticOptimizer", best_fitness=score)

    if not silent:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    return result
