"""Model cost monitor: whitelist / blacklist enforcement and savings estimate."""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import MODEL_BLACKLIST, MODEL_MONTHLY_COST_USD, MODEL_WHITELIST


@dataclass(frozen=True)
class CostReport:
    allowed_models: list[str]
    blocked_models: list[str]
    estimated_monthly_usd: float
    baseline_monthly_usd: float
    saved_monthly_usd: float = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "saved_monthly_usd",
            round(max(0.0, self.baseline_monthly_usd - self.estimated_monthly_usd), 2),
        )


def estimate_monthly_cost(models: list[str]) -> CostReport:
    allowed = [m for m in models if m in MODEL_WHITELIST]
    blocked = [m for m in models if m in MODEL_BLACKLIST]
    unknown = [m for m in models if m not in MODEL_WHITELIST and m not in MODEL_BLACKLIST]
    baseline = sum(MODEL_MONTHLY_COST_USD.get(m, 0.0) for m in models)
    actual = sum(MODEL_MONTHLY_COST_USD.get(m, 0.0) for m in allowed + unknown)
    return CostReport(
        allowed_models=sorted(set(allowed)),
        blocked_models=sorted(set(blocked)),
        estimated_monthly_usd=round(actual, 2),
        baseline_monthly_usd=round(baseline, 2),
    )
