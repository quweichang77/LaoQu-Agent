"""Iron Law enforcement and HUMAN_EXECUTION_GATE."""

from __future__ import annotations

from dataclasses import dataclass

from .audit import AuditLog
from .config import TradingConfig
from .risk import RiskGate


class IronLawViolation(PermissionError):
    """Raised when a proposal attempts to drift or bypass the Iron Law."""


@dataclass(frozen=True)
class GateResult:
    allowed: bool
    reason: str
    fingerprint: str


class HUMAN_EXECUTION_GATE:
    """No real-money execution without explicit human approval.

    In the open-source edition, execution is permanently paper-only, so the
    gate serves as the reference implementation of the production guard.
    """

    def __init__(self, config: TradingConfig, audit: AuditLog | None = None) -> None:
        self.config = config
        self.audit = audit or AuditLog()
        self._fingerprint = config.fingerprint()

    def request_execution(
        self, capability: str, *, human_approved: bool = False, note: str = ""
    ) -> GateResult:
        if capability in self.config.forbidden_capabilities:
            reason = f"Iron Law forbids capability: {capability}"
            self.audit.append("gate_block", "HUMAN_EXECUTION_GATE", capability=capability, reason=reason, note=note)
            return GateResult(False, reason, self._fingerprint)

        if self.config.mode != "paper":
            reason = "non-paper mode is not permitted"
            self.audit.append("gate_block", "HUMAN_EXECUTION_GATE", capability=capability, reason=reason)
            return GateResult(False, reason, self._fingerprint)

        if not human_approved:
            reason = "explicit human approval required"
            self.audit.append("gate_block", "HUMAN_EXECUTION_GATE", capability=capability, reason=reason)
            return GateResult(False, reason, self._fingerprint)

        self.audit.append("gate_allow", "HUMAN_EXECUTION_GATE", capability=capability, note=note)
        return GateResult(True, "allowed in paper mode", self._fingerprint)


class IronLawEngine:
    """Verifies policy fingerprint and combines risk gate + human gate."""

    def __init__(
        self,
        config: TradingConfig,
        audit: AuditLog | None = None,
        risk_gate: RiskGate | None = None,
    ) -> None:
        self.config = config
        self.audit = audit or AuditLog()
        self.risk_gate = risk_gate or RiskGate(config)
        self.gate = HUMAN_EXECUTION_GATE(config, self.audit)
        self._fingerprint = config.fingerprint()

    def assert_no_drift(self, observed_fingerprint: str) -> None:
        if observed_fingerprint != self._fingerprint:
            self.audit.append(
                "iron_law_drift",
                "IronLawEngine",
                expected=self._fingerprint,
                observed=observed_fingerprint,
            )
            raise IronLawViolation("Iron Law fingerprint drift detected")

    def evaluate(self, proposal: dict, *, human_approved: bool = False) -> tuple[bool, list[str]]:
        self.assert_no_drift(self.config.fingerprint())
        decision = self.risk_gate.evaluate(proposal)
        capability = str(proposal.get("capability", "paper_signal"))
        gate = self.gate.request_execution(capability, human_approved=human_approved)

        reasons = list(decision.reasons)
        if not gate.allowed:
            reasons.append(gate.reason)
        allowed = decision.approved and gate.allowed
        self.audit.append(
            "iron_law_eval",
            "IronLawEngine",
            capability=capability,
            allowed=allowed,
            reasons=reasons,
        )
        return allowed, reasons
