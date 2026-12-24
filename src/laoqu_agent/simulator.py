"""Paper-trading 'tuition budget' simulator.

Failure samples are deliberately preserved as learning material instead of
being hidden — the production system's core design philosophy.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .audit import AuditLog
from .committee import CommitteeDecision, LLMCommittee
from .config import TradingConfig
from .iron_law import IronLawEngine
from .risk import RiskGate


@dataclass
class FailureSample:
    step: int
    reason: str
    pnl_usdt: float
    price: float


@dataclass
class SimulationReport:
    steps: int
    proposals: int
    executed: int
    blocked_by_committee: int
    blocked_by_iron_law: int
    final_equity_usdt: float
    tuition_spent_usdt: float
    profit_rule_actions: dict[str, int] = field(default_factory=dict)
    failure_samples: list[FailureSample] = field(default_factory=list)


class TuitionSimulator:
    """Deterministic paper-only market simulator with governance checks."""

    def __init__(
        self,
        config: TradingConfig,
        *,
        audit: AuditLog | None = None,
        committee: LLMCommittee | None = None,
    ) -> None:
        self.config = config
        self.audit = audit or AuditLog()
        self.committee = committee or LLMCommittee(config)
        self.iron_law = IronLawEngine(config, self.audit)
        self.risk_gate = RiskGate(config)

    def generate_proposal(self, rng: random.Random, price: float) -> dict:
        direction = 1 if rng.random() > 0.45 else -1
        return {
            "capability": "paper_signal",
            "side": "long" if direction > 0 else "short",
            "price": round(price, 4),
            "leverage": 1.0,
            "stop_loss_enabled": True,
            "stop_loss_pct": self.config.min_stop_loss_pct,
            "position_pct": round(rng.uniform(0.01, self.config.max_position_pct), 4),
            "confidence": round(rng.uniform(0.55, 0.90), 4),
            "expected_edge": round(rng.uniform(-0.004, 0.006), 5),
            "liquidity_score": round(rng.uniform(0.3, 0.95), 4),
            "fee_bps": round(rng.uniform(5.0, 20.0), 2),
        }

    def run(self, steps: int = 40) -> SimulationReport:
        rng = random.Random(self.config.seed)
        price = 100.0
        equity = 1000.0
        tuition = 0.0
        executed = 0
        blocked_committee = 0
        blocked_iron_law = 0
        profit_actions: dict[str, int] = {"sell": 0, "top_up": 0, "hold": 0}
        failures: list[FailureSample] = []

        for step in range(steps):
            drift = rng.gauss(0.0, 1.2)
            price = max(10.0, round(price + drift, 4))
            proposal = self.generate_proposal(rng, price)
            decision: CommitteeDecision = self.committee.review(proposal)
            self.audit.append(
                "committee_decision",
                "LLMCommittee",
                step=step,
                approved=decision.approved,
                approvals=decision.approvals,
                avg_confidence=decision.avg_confidence,
            )
            if not decision.approved:
                blocked_committee += 1
                failures.append(FailureSample(step, "committee_rejected", 0.0, price))
                continue

            allowed, reasons = self.iron_law.evaluate(proposal, human_approved=True)
            if not allowed:
                blocked_iron_law += 1
                failures.append(FailureSample(step, "; ".join(reasons), 0.0, price))
                continue

            executed += 1
            sign = 1 if proposal["side"] == "long" else -1
            pnl = round(
                equity * proposal["position_pct"] * sign * (drift / 100.0), 4
            )
            equity = round(equity + pnl, 4)
            if pnl < 0:
                tuition += abs(pnl)
                failures.append(FailureSample(step, "paper_loss", pnl, price))

            rule = self.risk_gate.apply_profit_rules(equity)
            profit_actions[rule["action"]] += 1

        self.audit.append(
            "simulation_complete",
            "TuitionSimulator",
            steps=steps,
            final_equity_usdt=equity,
            tuition_spent_usdt=round(tuition, 4),
        )
        return SimulationReport(
            steps=steps,
            proposals=steps,
            executed=executed,
            blocked_by_committee=blocked_committee,
            blocked_by_iron_law=blocked_iron_law,
            final_equity_usdt=equity,
            tuition_spent_usdt=round(tuition, 4),
            profit_rule_actions=profit_actions,
            failure_samples=failures,
        )
