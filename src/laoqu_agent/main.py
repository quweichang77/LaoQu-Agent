"""Command-line interface for LaoQu-Agent."""

from __future__ import annotations

import argparse
import json

from .audit import AuditLog
from .config import TradingConfig
from .cost_monitor import estimate_monthly_cost
from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="laoqu-agent",
        description="Safety-first, paper-only automated trading governance skeleton.",
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--silent", action="store_true", help="Suppress JSON output")
    common.add_argument(
        "--auto-confirm",
        action="store_true",
        help="Auto-confirm paper-mode actions (never enables live trading)",
    )
    common.add_argument("--audit-path", default=None, help="Path to JSONL audit log")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", parents=[common], help="Run a paper-trading governance cycle")
    run.add_argument("--steps", type=int, default=40)
    run.add_argument("--generations", type=int, default=0)

    evolve = sub.add_parser("evolve", parents=[common], help="Run constrained genetic optimisation")
    evolve.add_argument("--generations", type=int, default=5)

    sub.add_parser("cost", parents=[common], help="Show model cost monitor report")
    sub.add_parser("verify-audit", parents=[common], help="Verify audit log hash chain")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = TradingConfig()

    if args.command == "run":
        run_pipeline(
            steps=args.steps,
            generations=args.generations,
            silent=args.silent,
            auto_confirm=args.auto_confirm,
            audit_path=args.audit_path,
            config=config,
        )
    elif args.command == "evolve":
        from .evolution import GeneticOptimizer
        from .pipeline import fitness_from_genome

        opt = GeneticOptimizer(
            config, lambda g: fitness_from_genome(g, config, steps=30)
        )
        best, score, history = opt.evolve(generations=args.generations)
        if not args.silent:
            print(
                json.dumps(
                    {"best_genome": best.as_dict(), "best_fitness": score, "history": history},
                    indent=2,
                )
            )
    elif args.command == "cost":
        report = estimate_monthly_cost(
            ["deepseek-v3-1-volc", "deepseek-v3", "qwen3.5:9b", "auto-pro"]
        )
        if not args.silent:
            print(json.dumps(report.__dict__, indent=2))
    elif args.command == "verify-audit":
        ok = AuditLog(args.audit_path).verify()
        if not args.silent:
            print(json.dumps({"verified": ok}))
        return 0 if ok else 1
    return 0
