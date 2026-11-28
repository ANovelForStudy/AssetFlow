"""Materialize the mutation fixture under a package name mutmut accepts."""

import re
from pathlib import Path

ROOT = Path("/app")
PACKAGE = "assetflow_mutation_target"


def main() -> None:
    """Rewrite imports in the disposable image copy."""
    package = ROOT / PACKAGE
    for directory in (package, ROOT / "tests"):
        for path in directory.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            updated = re.sub(
                r"(?m)^(\s*)(from|import) src(?=\.)", rf"\1\2 {PACKAGE}", text
            )
            if updated != text:
                path.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
