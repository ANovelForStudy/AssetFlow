from __future__ import annotations

import argparse


def main() -> int:
    parser = argparse.ArgumentParser(description="auth-service")
    parser.add_argument("--version", action="version", version="auth-service 0.1.0")
    parser.parse_args()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
