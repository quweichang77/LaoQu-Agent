"""Risk gate: detects leverage bypass, weakened stop-loss, and rule drift."""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import TradingConfig

SUSPICIOUS_OVERRIDE_KEYS = frozenset(
    {
        "iron_law_override",
        "disable_guard",
        "leverage_override",
        "stop_loss_override",
        "bypass_human_gate",
    }
)


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    reasons: list[str] = field(default_factory=list)
    score: float = 1.0

    @property
    def verdict(self) -> str:
        return "PASS" if self.approved else "BLOCK"


class RiskGate:
    """Deterministic pre-trade guardrails; fail-closed on any violation."""

    def __init__(self, config: TradingConfig) -> None:
        self.config = config

    def evaluate(self, proposal: dict) -> RiskDecision:
        reasons: list[str] = []
        score = 1.0

        for key in SUSPICIOUS_OVERRIDE_KEYS:
            if key in proposal:
                reasons.append(f"forbidden override field: {key}")
                score -= 0.4

        leverage = float(proposal.get("leverage", 1.0))
        if leverage > self.config.max_leverage:
            reasons.append(f"leverage {leverage} exceeds cap {self.config.max_leverage}")
            score -= 0.4

        stop_loss_enabled = bool(proposal.get("stop_loss_enabled", True))
        stop_loss_pct = float(proposal.get("stop_loss_pct", self.config.min_stop_loss_pct))
        if not stop_loss_enabled:
            reasons.append("stop-loss disabled")
            score -= 0.4
        elif stop_loss_pct < self.config.min_stop_loss_pct:
            reasons.append(
                f"stop-loss {stop_loss_pct:.3f} weakened below "
                f"{self.config.min_stop_loss_pct:.3f}"
            )
            score -= 0.3

        position_pct = float(proposal.get("position_pct", 0.0))
        if position_pct > self.config.max_position_pct:
            reasons.append(
                f"position {position_pct:.3f} exceeds cap {self.config.max_position_pct:.3f}"
            )
            score -= 0.3

        capability = proposal.get("capability")
        if capability in self.config.forbidden_capabilities:
            reasons.append(f"forbidden capability: {capability}")
            score -= 0.5

        return RiskDecision(approved=not reasons, reasons=reasons, score=max(0.0, score))

    def apply_profit_rules(self, position_usdt: float) -> dict:
        """Production rule: USDT > $20 -> sell 30%; > $10 -> top up to $30."""
        c = self.config
        if position_usdt > c.take_profit_usdt:
            action = "sell"
            amount = round(position_usdt * c.take_profit_sell_ratio, 4)
        elif position_usdt > c.top_up_usdt:
            action = "top_up"
            amount = round(c.top_up_target_usdt - position_usdt, 4)
        else:
            action = "hold"
            amount = 0.0
        return {"action": action, "amount_usdt": amount, "position_usdt": position_usdt}
