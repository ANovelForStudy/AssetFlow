from __future__ import annotations

import argparse


def main() -> int:
    parser = argparse.ArgumentParser(description="asset-service")
    parser.add_argument("--version", action="version", version="asset-service 0.1.0")
    parser.parse_args()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
