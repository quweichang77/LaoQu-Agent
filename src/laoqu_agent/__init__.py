"""LaoQu-Agent: safety-first, paper-only trading governance skeleton."""

from .audit import AuditLog
from .committee import LLMCommittee
from .config import TradingConfig
from .iron_law import HUMAN_EXECUTION_GATE, IronLawEngine, IronLawViolation
from .pipeline import run_pipeline
from .risk import RiskGate

__version__ = "0.2.0"

__all__ = [
    "AuditLog",
    "HUMAN_EXECUTION_GATE",
    "IronLawEngine",
    "IronLawViolation",
    "LLMCommittee",
    "RiskGate",
    "TradingConfig",
    "run_pipeline",
    "__version__",
]
