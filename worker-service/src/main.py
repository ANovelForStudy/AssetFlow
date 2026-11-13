from __future__ import annotations

import argparse


def main() -> int:
    parser = argparse.ArgumentParser(description="worker-service")
    parser.add_argument("--version", action="store_true", help="print version")
    args = parser.parse_args()

    if args.version:
        print("worker-service 0.1.0")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
