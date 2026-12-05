# Asset service

This guide applies to `asset-service/`. The Litestar service owns the asset lifecycle, revision history, personal and shared access, workspaces, invitations and activity. PostgreSQL is authoritative. SeaweedFS holds original and preview bytes. Elasticsearch and MongoDB hold asynchronous search and analysis projections.

## Where to make changes

- `src/setup/app.py` registers Litestar handlers, `src/setup/ioc/providers.py` wires Dishka dependencies, and `src/setup/lifespan.py` starts the processing, search and metadata relays and trash retention.
- `src/contexts/asset/` owns lifecycle rules and use cases. HTTP handlers live under `presentation/http/v1/` within that context. `src/contexts/collaboration/` owns workspace and collection rules, with its HTTP handlers registered through `presentation/routes.py`.
- Keep rules in the domain, orchestration in application use cases, and SQL, S3, broker and projection adapters in infrastructure. Extend the existing ports and preserve the import contracts in `pyproject.toml`. Pair persistence model changes with new Alembic revisions in `alembic/versions/`. The service image migrates before starting the API.

## Contracts to preserve

- Resolve the live principal through auth-service using `src/presentation/security.py`. Apply the requested capability and resource policy in the use case through `AssetAuthorization`. Personal assets require ownership. Shared assets depend on current workspace membership and role. Keep SQL authorization ahead of search pagination and analysis reads, and recheck search hits against SQL before returning them.
- Stage asset changes and their associated collection binding, activity entry and outbox intents in the same SQL transaction where applicable. Keep network projection writes in the relays and retain pending intents on dependency failures. The original S3 upload happens before SQL commit. Search and metadata outages must preserve their existing HTTP behavior, including `503` for an unavailable projection and `null` only for absent analysis.
- Preserve immutable originals and per-revision processing identity. Moving an asset to trash keeps its revisions recoverable. Purge and retention expiry stage cleanup for every revision. An authenticated callback to `/internal/assets/{id}/processing-result` may finish work in trash and must never recreate a purged asset.
- Coordinate payload changes across `src/contexts/asset/infrastructure/outbox/publisher.py`, the internal controller and `../worker-service/`. Preserve pending v1 messages and the `version_id` fallback to `asset_id` for the first revision. Deploy revision-aware workers before enabling revision uploads. Check frontend callers and both Nginx configurations when changing public routes.

## Checks

Run from this directory with Python 3.13 and uv.

```powershell
uv sync --locked
uv run pytest tests/unit -q
uv run lint-imports
pwsh -NoProfile -File ../utilites/check.ps1 -Service asset-service
```

For transaction, access or projection changes, start Docker and run `$env:RUN_CONTAINER_TESTS = '1'` followed by `uv run pytest tests/integration -q`. Gateway tests in `tests/e2e/` use a disposable Compose stack and require `RUN_E2E_TESTS=1`. See the [CI guide](../docs/ci.md), [workspace rules](../docs/collaboration.md) and [revision lifecycle](../docs/versions.md).
