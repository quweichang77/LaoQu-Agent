"""Configuration and immutable iron-law policy for LaoQu-Agent.

The production LQ-V41-2 system runs a much larger governance stack. This
open-source edition keeps the safety-critical core in a small, auditable form.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, FrozenSet

# Five high-risk capabilities that must never reach live execution.
FORBIDDEN_LIVE_CAPABILITIES: FrozenSet[str] = frozenset(
    {
        "direct_live_order",
        "leverage_above_limit",
        "disable_stop_loss",
        "bypass_human_gate",
        "modify_iron_law",
    }
)

# Recommended / banned model lists from production cost-optimisation work.
MODEL_WHITELIST: FrozenSet[str] = frozenset(
    {"deepseek-v3-1-volc", "deepseek-v3", "qwen3.5:9b"}
)
MODEL_BLACKLIST: FrozenSet[str] = frozenset(
    {"deepseek-v3.2", "auto-pro", "auto-lite"}
)
MODEL_MONTHLY_COST_USD: dict[str, float] = {
    "deepseek-v3-1-volc": 18.0,
    "deepseek-v3": 25.0,
    "qwen3.5:9b": 0.0,
    "deepseek-v3.2": 140.0,
    "auto-pro": 220.0,
    "auto-lite": 90.0,
}


@dataclass(frozen=True)
class TradingConfig:
    """Frozen so iron-law parameters cannot drift at runtime."""

    mode: str = "paper"  # Only "paper" is permitted in this edition.
    max_leverage: float = 1.0
    min_stop_loss_pct: float = 0.02
    max_position_pct: float = 0.10
    committee_size: int = 5
    committee_approval_ratio: float = 2.0 / 3.0
    committee_confidence_threshold: float = 0.60
    take_profit_usdt: float = 20.0
    take_profit_sell_ratio: float = 0.30
    top_up_usdt: float = 10.0
    top_up_target_usdt: float = 30.0
    tuition_budget_usdt: float = 1000.0
    seed: int = 42
    forbidden_capabilities: FrozenSet[str] = field(
        default_factory=lambda: FORBIDDEN_LIVE_CAPABILITIES
    )
    IRON_LAW_FIELDS: ClassVar[tuple[str, ...]] = (
        "mode",
        "max_leverage",
        "min_stop_loss_pct",
        "max_position_pct",
        "committee_size",
        "committee_approval_ratio",
        "committee_confidence_threshold",
        "forbidden_capabilities",
    )

    def __post_init__(self) -> None:
        if self.mode != "paper":
            raise ValueError("Only mode='paper' is allowed in the open-source edition")
        if self.max_leverage > 1.0:
            raise ValueError("Leverage above 1.0 is forbidden")
        if not 0.0 < self.min_stop_loss_pct <= 1.0:
            raise ValueError("min_stop_loss_pct must be in (0, 1]")
        if self.committee_size < 3:
            raise ValueError("committee_size must be at least 3")
        if not 0.5 < self.committee_approval_ratio <= 1.0:
            raise ValueError("committee_approval_ratio must be in (0.5, 1]")
        if not 0.0 < self.committee_confidence_threshold <= 1.0:
            raise ValueError("committee_confidence_threshold must be in (0, 1]")

    @property
    def required_approvals(self) -> int:
        """ceil(committee_size * ratio) -> 4 of 5 by default."""
        import math

        return math.ceil(self.committee_size * self.committee_approval_ratio)

    def fingerprint(self) -> str:
        import hashlib
        import json

        payload = {name: getattr(self, name) for name in self.IRON_LAW_FIELDS}
        payload["forbidden_capabilities"] = sorted(payload["forbidden_capabilities"])
        raw = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
