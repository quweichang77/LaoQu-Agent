# LaoQu-Agent

**Safety-first, paper-only AI governance skeleton for quantitative trading automation.**

LaoQu-Agent is the open-source, reduced edition of the governance core behind LQ-V41-2 ("Laoqu Profit Engine"), a multi-node automated trading research system. It is a **standalone project**: it does not import from, reference, or depend on any private trading codebase.

The gap it fills: most open-source trading bots optimise for *placing orders*. Very few ship reusable **risk gates**, **tamper-evident decision audit logs**, or a **multi-expert committee** with hard human-in-the-loop constraints. This repo releases that governance layer under the MIT license for quant researchers, independent developers, and education.

> **Safety notice:** This edition is permanently **paper-only**. There are no exchange adapters, no order endpoints, no API keys, and no leverage above 1.0. It is a research and governance framework, not financial advice.

## Architecture

```text
                    ┌────────────────────────────┐
   proposal ───────▶ │   LLMCommittee (5 experts) │  2/3 majority + 60% confidence
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │  IronLawEngine / RiskGate   │  frozen config, no leverage bypass,
                    │  + HUMAN_EXECUTION_GATE     │  no weakened stop-loss, no rule drift
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │  TuitionSimulator (paper)   │  preserves failure samples as
                    │  + GeneticOptimizer         │  "tuition budget" learning data
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │  AuditLog (SHA-256 chain)   │  every decision is verifiable
                    └────────────────────────────┘
```

## What's inside

| Module | Responsibility |
|---|---|
| `config.py` | Frozen `TradingConfig`, five forbidden live capabilities, model whitelist/blacklist, Iron Law fingerprint |
| `committee.py` | Five-expert committee: 2/3 majority vote AND 60% confidence threshold; pluggable `Reviewer` protocol for real LLM reviewers |
| `risk.py` | Pre-trade risk gate: detects leverage bypass, stop-loss weakening, position overruns, override fields; production take-profit/stop-loss rules (`USDT > $20 → sell 30%`, `> $10 → top up to $30`) |
| `iron_law.py` | `IronLawEngine` + `HUMAN_EXECUTION_GATE`: fail-closed enforcement with drift detection |
| `audit.py` | Append-only, hash-chained JSONL decision log with `verify()` |
| `simulator.py` | Deterministic paper-trading "tuition budget" engine that deliberately preserves failure samples |
| `evolution.py` | Reproducible genetic algorithm over strategy parameters, constrained by the Iron Law |
| `cost_monitor.py` | Model cost estimation with whitelist/blacklist enforcement |
| `pipeline.py` / `main.py` | CLI orchestration (`--silent`, `--auto-confirm`, paper-only) |

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -e .
pip install -r requirements.txt   # dev/test dependency (pytest)
python -m laoqu_agent run --steps 40
```

CLI examples:

```bash
python -m laoqu_agent run --steps 40 --generations 3 --audit-path ./audit.jsonl
python -m laoqu_agent evolve --generations 5
python -m laoqu_agent cost
python -m laoqu_agent verify-audit --audit-path ./audit.jsonl
python -m laoqu_agent run --silent --auto-confirm --steps 20
```

Or run the example script:

```bash
python examples/quickstart.py
```

Run tests:

```bash
pytest
```

## Design philosophy

1. **Iron Law cannot drift.** Policy lives in a frozen dataclass; a SHA-256 fingerprint is checked before every evaluation.
2. **Fail closed.** Any unknown override key, excessive leverage, disabled stop-loss, or missing human approval blocks the proposal.
3. **Failures are tuition, not shame.** Losing paper trades and rejected proposals are logged as `FailureSample` records for strategy evolution.
4. **Auditable by default.** Every committee vote, gate decision, and simulation result is written to a tamper-evident hash chain.

## Relationship to LQ-V41-2

The production LQ-V41-2 system (~764 Python files, ~218k lines, multi-node on Tencent Cloud / Oracle / Huawei Cloud Japan) adds distributed READY experiments, multi-LLM committee backends, unattended runtime, and multi-node failover. This repository distils its **safety-critical governance core** into a small, readable, dependency-free codebase that anyone can run and audit locally.

## Roadmap

- [ ] Pluggable LLM-backed `Reviewer` implementations with confidence logging
- [ ] More failure-sample analytics and regression fixtures
- [ ] Async multi-node experiment scheduler (paper-only)
- [ ] CI workflow for `pytest` + security lint

## Contributing

Issues and PRs are welcome. Please read `AGENTS.md` first — in particular, never submit live-trading capabilities or Iron Law relaxations.

## License

MIT — see [LICENSE](LICENSE).
