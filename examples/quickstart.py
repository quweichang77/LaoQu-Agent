"""Minimal example: run one paper-only governance cycle without any API keys."""

from laoqu_agent import TradingConfig, run_pipeline

if __name__ == "__main__":
    config = TradingConfig()
    print("Iron Law fingerprint:", config.fingerprint())
    run_pipeline(steps=20, silent=False, config=config)
