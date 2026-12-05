# AssetFlow agent instructions

This file applies to the whole repository. Read the nearest service guide before
editing that service. Service guides add local contracts and validation commands.

## Scope and architecture

- Preserve existing work in the tree. Inspect the relevant caller, adapter, tests,
  and configuration before editing. Keep commits focused and stage exact paths.
- Keep the three Python services independently installable and deployable.
  Keep database access and migrations with the service that owns those records.
  Integrate services through their HTTP or RabbitMQ contracts. Keep framework,
  broker, and persistence types out of domain code and keep use cases dependent
  on domain objects and ports.
- Follow the existing package boundaries. For a new HTTP operation, use a
  dedicated endpoint package with separate schemas and documentation modules
  where needed. Wire dependencies in the service composition root.
- Preserve compatibility for deployed clients, existing records, and queued
  messages. For contract changes, identify the affected producers and consumers,
  record the supported rollout order, and test the old and new paths.
- Treat PostgreSQL, S3, and the message broker as different failure boundaries.
  Preserve shared database transactions for state and outbox intents. Check
  retries, duplicate delivery, and partial failure when they apply.
- Keep local secrets and session material out of diffs, fixtures, examples, and
  outputs. Use synthetic accounts and disposable data for validation. Keep
  unrelated containers, volumes, branches, and remote settings outside the task.

## Python code and tests

- Use Python 3.13 and the service's locked uv environment. Keep dependency
  changes scoped to their service and update its own `uv.lock`.
- Annotate parameters and return types, including constructors, fixtures,
  mocks' callbacks, and tests. Use Google-style docstrings for public contracts
  where documentation adds information. Write large numbers as `10_000`.
- Use the checked-in Ruff, ty, mypy, and Import Linter configuration. Fix the
  underlying violation. A narrow suppression requires a concrete reason and
  applies only to the incompatible line or symbol.
- Use structured Loguru fields and the existing telemetry conventions. Keep
  trace propagation across requests and messages intact. Use bounded fields
  and omit credentials, file contents, and other sensitive values.
- Name tests by observable behavior. Arrange, act, and assert in separate
  blocks. Parametrize variations and use Hypothesis for invariants with broad
  input spaces. Use existing pytest markers and English Allure epic/feature
  labels for new suites.
- Keep unit tests independent of Docker, network, and timing. Use disposable
  PostgreSQL and MongoDB through Testcontainers or the CI-provided fixture
  endpoints for persistence checks. Test cross-service behavior through the
  same-origin gateway when a change crosses a public or wire boundary.

## Required checks

Run the following from the repository root before committing Python or
cross-service changes. For a single service, pass its name as `-Service`.
This script checks ty, mypy, Ruff lint and formatting, Import Linter, and
Python unit tests. The full run also checks Nuxt types, Vitest, Prettier,
and Ruff for shared Python utilities.

```powershell
pwsh -NoProfile -File utilites/check.ps1
```

Run Pyrefly and Bandit from each affected Python service directory in addition
to the script. The following commands show the full equivalent service
sequence, including those two CI checks. Add `alembic` to the Ruff targets
for services with migrations. Keep applicable checks green before committing,
run affected integration and end-to-end suites when their dependencies are
available, and report any checks you could not run with the reason.

```powershell
uv sync --locked
uv run ty check src tests
uv run mypy src tests
uv run ruff check src tests pyproject.toml
uv run ruff format --check src tests pyproject.toml
uv run lint-imports
uv run pyrefly check src tests
uv run bandit -q -r src -ll
uv run pytest tests/unit -n 2 -q
```

## Frontend and delivery

- Keep frontend dependency changes in the Bun lockfile. Use the Nuxt
  typecheck, Vitest, and Prettier commands in `utilites/check.ps1`. Test altered
  browser workflows with the existing Playwright setup when a live stack is
  available. Workspace and global permissions are enforced by the APIs. Keep
  UI controls and cached data scoped to the current identity and resource.
- For startup, route, dependency, or image changes, validate the affected
  Compose and Helm configuration. Check deployment values, migrations,
  readiness, and the gateway flow where affected. Treat a rendered chart,
  a green pipeline, and a live deployment as separate verification results.
- Keep helpers in `utilites/`. Update the related README or runbook when a
  command, environment variable, or operational assumption changes.
- Use small conventional commits with an English imperative summary and an
  appropriate scope, for example `fix(asset-service): preserve search isolation`.
  Keep pre-push checks enabled. Push only when requested and verify the
  intended remote and ref after pushing.

See [CI and reports](docs/ci.md), [observability](docs/observability.md),
and [Kubernetes](docs/kubernetes.md) for current operational instructions.
