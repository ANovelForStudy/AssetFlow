from __future__ import annotations

import argparse

from src.presentation.rabbitmq.consumer import run_worker


def main() -> int:
    parser = argparse.ArgumentParser(description="worker-service")
    parser.add_argument("--version", action="store_true", help="print version")
    args = parser.parse_args()

    if args.version:
        print("worker-service 0.1.0")
        return 0
    run_worker()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
