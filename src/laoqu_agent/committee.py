"""Multi-LLM expert committee with 2/3 majority and 60% confidence gate."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Protocol

from .config import TradingConfig


@dataclass(frozen=True)
class ExpertOpinion:
    name: str
    approve: bool
    confidence: float
    rationale: str


class Reviewer(Protocol):
    def review(self, proposal: dict) -> ExpertOpinion: ...


@dataclass(frozen=True)
class CommitteeDecision:
    approved: bool
    approvals: int
    total: int
    avg_confidence: float
    opinions: list[ExpertOpinion] = field(default_factory=list)


class RuleBasedReviewer:
    """Deterministic stand-in for an LLM reviewer; keeps the repo offline-runnable.

    Replace with a real LLM-backed Reviewer in downstream deployments.
    """

    def __init__(self, name: str, focus: str) -> None:
        self.name = name
        self.focus = focus

    def review(self, proposal: dict) -> ExpertOpinion:
        leverage = float(proposal.get("leverage", 1.0))
        stop_loss_pct = float(proposal.get("stop_loss_pct", 0.05))
        position_pct = float(proposal.get("position_pct", 0.05))
        confidence = float(proposal.get("confidence", 0.72))
        edge = float(proposal.get("expected_edge", 0.0))

        if self.focus == "risk":
            approve = leverage <= 1.0 and stop_loss_pct >= 0.02 and position_pct <= 0.10
            rationale = "risk limits respected" if approve else "risk limits violated"
        elif self.focus == "liquidity":
            approve = float(proposal.get("liquidity_score", 0.8)) >= 0.5
            rationale = "liquidity adequate" if approve else "thin liquidity"
        elif self.focus == "cost":
            approve = float(proposal.get("fee_bps", 10.0)) <= 30.0
            rationale = "fee within budget" if approve else "fee too high"
        elif self.focus == "trend":
            approve = edge >= 0.0
            rationale = "non-negative expected edge" if approve else "negative edge"
        else:  # governance
            approve = not any(
                k in proposal
                for k in ("iron_law_override", "disable_guard", "leverage_override")
            )
            rationale = "no governance override" if approve else "override detected"

        return ExpertOpinion(
            name=self.name,
            approve=approve,
            confidence=round(min(1.0, max(0.0, confidence)), 4),
            rationale=rationale,
        )


def default_reviewers() -> list[Reviewer]:
    return [
        RuleBasedReviewer("risk_expert", "risk"),
        RuleBasedReviewer("liquidity_expert", "liquidity"),
        RuleBasedReviewer("cost_expert", "cost"),
        RuleBasedReviewer("trend_expert", "trend"),
        RuleBasedReviewer("governance_expert", "governance"),
    ]


class LLMCommittee:
    """Five-expert committee: 2/3 majority vote AND 60% confidence threshold."""

    def __init__(
        self,
        config: TradingConfig,
        reviewers: list[Reviewer] | Callable[[], list[Reviewer]] | None = None,
    ) -> None:
        self.config = config
        self._reviewers = reviewers

    def review(self, proposal: dict) -> CommitteeDecision:
        pool = (
            self._reviewers()
            if callable(self._reviewers)
            else (self._reviewers or default_reviewers())
        )
        opinions = [r.review(proposal) for r in pool[: self.config.committee_size]]
        approvals = sum(1 for o in opinions if o.approve)
        avg_confidence = (
            sum(o.confidence for o in opinions) / len(opinions) if opinions else 0.0
        )
        approved = (
            approvals >= self.config.required_approvals
            and avg_confidence >= self.config.committee_confidence_threshold
        )
        return CommitteeDecision(
            approved=approved,
            approvals=approvals,
            total=len(opinions),
            avg_confidence=round(avg_confidence, 4),
            opinions=opinions,
        )
