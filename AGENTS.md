# Agent collaboration rules

- This repository is a standalone open-source project; it does not import from or depend on any private trading codebase.
- **Paper-only**: never add exchange API credentials, live order endpoints, or leverage > 1.0.
- Every governance decision must go through `IronLawEngine` and write an `AuditLog` event.
- `TradingConfig` is frozen; changes to iron-law fields must be a reviewed PR, not a runtime override.
- Add a failing test first for any bug fix, then fix it, then run `pytest`.
- Keep the core dependency-free (Python stdlib); dev dependencies are pinned in `requirements.txt`.
