"""Run real gateway workflows against a disposable Compose project."""

import os
import shutil
import subprocess  # ruff: ignore[suspicious-subprocess-import]
import sys
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import allure
import pytest
from testcontainers.compose import DockerCompose

ROOT = Path(__file__).resolve().parents[3]
pytestmark = [
    allure.epic("Cross-Service Workflows"),
    allure.feature("Gateway and Browser"),
    pytest.mark.usefixtures("stack"),
    pytest.mark.skipif(
        os.getenv("RUN_E2E_TESTS") != "1",
        reason="Set RUN_E2E_TESTS=1 to start the full stack",
    ),
]


@pytest.fixture(scope="module")
def stack() -> Iterator[None]:
    """Start a uniquely named stack and tear down its own volumes."""
    with pytest.MonkeyPatch.context() as env:
        env.setenv("COMPOSE_PROJECT_NAME", f"assetflow-e2e-{uuid4().hex[:12]}")
        env.setenv("COMPOSE_PROFILES", "")
        compose_files = ["compose.yaml", "e2e.yaml"]
        use_published = bool(os.getenv("ASSETFLOW_E2E_IMAGE_PREFIX"))
        if use_published:
            compose_files.append("e2e-published.yaml")
        with DockerCompose(
            ROOT / "infrastructure" / "compose",
            compose_file_name=compose_files,
            build=not use_published,
        ):
            yield


@pytest.mark.regression
@pytest.mark.timeout(900)
def test_member_can_process_and_recover_private_assets() -> None:
    subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
        [sys.executable, str(ROOT / "utilites" / "smoke.py")],
        check=True,
        timeout=180,
    )


@pytest.mark.timeout(900)
@pytest.mark.skipif(os.getenv("RUN_BROWSER_TESTS") != "1", reason="Opt into Chromium")
def test_member_can_upload_from_the_browser() -> None:
    bun = shutil.which("bun")
    if bun is None:
        pytest.fail("Bun is required to run the browser scenario")
    subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
        [bun, "run", "test:e2e"],
        cwd=ROOT / "frontend",
        check=True,
        timeout=120,
    )


@pytest.mark.stress
@pytest.mark.timeout(900)
@pytest.mark.skipif(os.getenv("RUN_STRESS_TESTS") != "1", reason="Opt into bounded load")
def test_asset_listing_remains_available_under_concurrent_reads() -> None:
    subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
        [sys.executable, str(ROOT / "utilites" / "stress.py")],
        check=True,
        timeout=120,
    )
