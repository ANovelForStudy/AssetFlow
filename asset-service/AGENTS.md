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

## Authorization, consistency, and migrations

- Test personal ownership and shared workspace roles independently. Where
  results cross search, storage, metadata, preview, or historical revision
  boundaries, authorize the exact resource before returning bytes or
  information. Test access after membership revocation and with stale
  projection hits. Treat JWT role claims as insufficient for workspace access.
- Require workspace-local `audit:read` for activity. Use the shared SQL
  transaction for journal entries and the action they describe. Keep private
  assets and invitation secrets outside the workspace journal. Verify
  actor/action filters, cursor scope, and rollback when changing that feed.
- Preserve recovery of the complete version history until purge or retention
  expiry. For concurrent version and lifecycle changes, check existing row
  locks and commit points. Treat S3 writes outside PostgreSQL as separate
  operations and verify failure handling around the SQL transaction.
- Add a forward Alembic revision for persistent schema changes and verify
  upgrades from the previous schema against disposable PostgreSQL. Preserve
  projection and outbox rows for already committed actions across upgrades.
- For internal callbacks, check the worker authorization boundary and the
  response to older and repeated results. When changing the wire contract,
  update both sides together and test valid legacy messages.

## Service validation

Follow the [repository checks](../AGENTS.md#required-checks) with
`-Service asset-service` and include `alembic` in Ruff lint and format targets.
Cover policy and lifecycle changes with the existing access, version, search,
collaboration, and activity unit suites. Use real persistence tests to verify
SQL authorization, locking, outbox intents, projection retries, and rollback.

```powershell
$env:RUN_CONTAINER_TESTS = '1'
uv run pytest tests/integration -q
```

For gateway, producer/consumer, or login-to-asset changes, use the disposable
Compose suite below. Add `RUN_BROWSER_TESTS=1` for the browser scenario or
`RUN_STRESS_TESTS=1` for the bounded load scenario when relevant.

```powershell
$env:RUN_E2E_TESTS = '1'
uv run pytest tests/e2e -q
```

See the [CI guide](../docs/ci.md), [workspace rules](../docs/collaboration.md)
and [revision lifecycle](../docs/versions.md).
