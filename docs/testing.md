# Testing AssetFlow

Run the fast checks from a PowerShell 7 shell at the repository root. Install uv and Bun, then install frontend packages with `bun install --frozen-lockfile` from `frontend`.

```powershell
pwsh -NoProfile -File utilites/install-hooks.ps1
pwsh -NoProfile -File utilites/check.ps1
```

The hook runs ty, mypy, Ruff lint and format checks, Import Linter, and unit tests before a push. Python unit tests use two xdist workers and print branch coverage per service. The frontend runs type checks, Vitest and Prettier. The hook uses the local Git hooks path and can be installed per clone. From a service directory, select a narrower suite if needed:

```powershell
uv run pytest tests/unit -n 2 -m regression
uv run pytest tests/unit -m property
uv run pytest tests/unit --cov=src --cov-report=html
```

The `unit`, `integration` and `e2e` markers follow suite directories. Apply `regression` to known failure modes, `property` to generated invariants, and `stress` to bounded load. For Hypothesis failures, keep the minimized input or reported reproduction blob with the issue.

## Containers and browser

Use Docker's local engine. Run integration tests serially from the repository root:

```powershell
$env:RUN_CONTAINER_TESTS = '1'
uv run --directory auth-service pytest tests/integration
uv run --directory asset-service pytest tests/integration
Remove-Item Env:RUN_CONTAINER_TESTS
```

The full stack suite requires the usual local Compose bootstrap files. It starts a unique Compose project and removes its test volumes when it finishes. The gateway uses localhost port 8080 because OAuth registers that origin. Free this port before running the suite. The launcher uses the local bootstrap key and credentials and disables optional observability and administration services.

```powershell
uv run --project auth-service python utilites/bootstrap.py
Push-Location frontend
bun install --frozen-lockfile
bun run playwright install chromium
Pop-Location
$env:RUN_E2E_TESTS = '1'
$env:RUN_BROWSER_TESTS = '1'
$env:RUN_STRESS_TESTS = '1'
uv run --directory asset-service pytest tests/e2e -s
Remove-Item Env:RUN_E2E_TESTS, Env:RUN_BROWSER_TESTS, Env:RUN_STRESS_TESTS
```

Set just `RUN_E2E_TESTS` for the HTTP workflow. It covers login with PKCE, role and ownership checks, asynchronous processing, metadata and search, deletion and recovery, and refresh replay behavior. The optional Chromium scenario signs up and uploads from the UI, then waits for the worker result. It retains Playwright traces on failure under `frontend/test-results`. When run directly against a local deployment, `utilites/smoke.py` leaves its generated accounts and moves the test asset back to trash.

The bounded load scenario registers one test member and measures authenticated asset listing with 200 requests and concurrency 10. It prints failure count, throughput, and p50/p95 latency, and exits nonzero on a request failure. It is a local check of a fresh user's list path. For a running local stack, invoke `uv run --project asset-service python utilites/stress.py --requests 200 --concurrency 10`.

## Mutation testing

Run mutmut in a Linux container on Windows. The initial target is the immutable asset revision's terminal transition. This keeps a local run small and makes survivors easy to inspect. Mutmut 3.9 reserves the package name `src`. The image renames its disposable copy of that package and updates imports before running the tests.

```powershell
docker build -f infrastructure/compose/mutation.Dockerfile -t assetflow-mutation:local .
docker run --rm --cpus 2 assetflow-mutation:local
```

To list surviving mutations by name, run both commands in the same container:

```powershell
docker run --rm --cpus 2 --entrypoint sh assetflow-mutation:local -c 'uv run --no-sync mutmut run --max-children 2 && uv run --no-sync mutmut results'
```

A surviving mutation can reveal a missing assertion or an equivalent change. Use the output to decide which behavior to test before expanding the mutation scope.

## Allure reports

Pytest modules declare an English Allure epic and feature. The repository's Allure Report 3 configuration groups scenarios such as **OAuth and Token Lifecycle**,
**Revision History**, and **Message Delivery and Retry**, while the pytest suite
markers continue to distinguish unit, integration, and end-to-end tests.

From the repository root, collect the three unit suites into one fresh directory.
Use a new results directory for each run. The same flag can collect integration
or gateway tests when their runtime opt-ins are set.

```powershell
$results = Join-Path $PWD ".local/allure/$([guid]::NewGuid().ToString('N'))"
foreach ($service in 'auth-service', 'asset-service', 'worker-service') {
    uv run --directory $service pytest tests/unit -n 2 --alluredir $results --allure-no-capture
    if ($LASTEXITCODE -ne 0) { break }
}
allure generate $results -o "$results-report"
allure open "$results-report"
```

Install the [Allure Report 3 CLI](https://allurereport.org/docs/v3/install/) for the HTML
commands. Pytest writes results without the CLI. To run a single feature, use
`uv run --directory asset-service pytest tests/unit --allure-features "Revision History"`.
