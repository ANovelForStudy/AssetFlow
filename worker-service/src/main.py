from __future__ import annotations

import argparse

from src.presentation.rabbitmq.consumer import run_worker


def main() -> int:
    parser = argparse.ArgumentParser(description="worker-service")
    parser.add_argument("--version", action="version", version="worker-service 0.1.0")
    parser.parse_args()
    run_worker()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
