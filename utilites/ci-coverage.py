"""Combine each service's coverage before generating GitLab reports."""

import os
import subprocess  # ruff: ignore[suspicious-subprocess-import]
import sys
from pathlib import Path

from defusedxml import ElementTree

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
SERVICES = ("auth-service", "asset-service", "worker-service")


def coverage(service: str, data_file: Path, *args: str) -> None:
    """Use the service's coverage configuration and relative source paths."""
    subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
        [sys.executable, "-m", "coverage", *args],
        cwd=ROOT / service,
        env={**os.environ, "COVERAGE_FILE": str(data_file)},
        check=True,
    )


def normalize(service: str, report: Path) -> tuple[int, int]:
    """Make Cobertura class paths relative to the monorepo checkout."""
    tree = ElementTree.parse(report)
    document = tree.getroot()
    for source in document.findall("./sources/source"):
        source.text = "."
    for entry in document.iter("class"):
        name = Path(entry.attrib["filename"])
        relative = name if name.parts[0] == "src" else Path("src", name)
        path = (ROOT / service / relative).resolve()
        entry.set("filename", path.relative_to(ROOT).as_posix())
    tree.write(report, encoding="utf-8", xml_declaration=True)
    return int(document.attrib["lines-covered"]), int(document.attrib["lines-valid"])


def report_service(service: str) -> tuple[int, int]:
    """Combine statement and branch hits across unit and integration runs."""
    suites = ("unit",) if service == "worker-service" else ("unit", "integration")
    inputs = [REPORTS / suite / service / "coverage-data" for suite in suites]
    output = REPORTS / "coverage" / service
    output.mkdir(parents=True, exist_ok=True)
    data_file = output / "coverage-data"
    report = output / "coverage.xml"
    coverage(service, data_file, "combine", "--keep", *(str(path) for path in inputs))
    coverage(service, data_file, "xml", "-o", str(report))
    coverage(service, data_file, "html", "-d", str(output / "html"))
    return normalize(service, report)


def main() -> None:
    """Print weighted Python line coverage for the GitLab coverage widget."""
    covered = total = 0
    for service in SERVICES:
        service_covered, service_total = report_service(service)
        covered += service_covered
        total += service_total
    if not total:
        message = "No Python source lines found in coverage reports"
        raise ValueError(message)
    print(f"Python line coverage: {covered / total:.2%}")


if __name__ == "__main__":
    main()
