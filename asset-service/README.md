# Asset service

Litestar service owning the asset lifecycle and access boundary. It accepts files, stores originals in S3, records authoritative metadata in its PostgreSQL database and schedules processing. It also owns MongoDB analysis documents and the Elasticsearch search projection.

## Run

Use the [root Compose quick start](../README.md). The image applies Alembic migrations before starting Litestar. PostgreSQL, RabbitMQ, SeaweedFS and auth-service are its core dependencies. MongoDB and Elasticsearch projections recover asynchronously after outages.

## Data ownership

| Store | Responsibility | Consistency |
| --- | --- | --- |
| Asset PostgreSQL | Owner, filename, MIME type, size, state and object keys | Authoritative |
| Processing outbox | Durable process/delete intent | Same transaction as lifecycle changes |
| Search outbox → Elasticsearch | Filename prefix search | Eventually consistent; results rechecked in SQL |
| Metadata outbox → MongoDB | Versioned technical analysis | Eventually consistent; SQL authorization before reads |
| SeaweedFS S3 | Original and deterministic preview objects | Separate storage boundary |

No other application service accesses these databases. Workers report through an authenticated internal callback. Domain entities enforce state transitions; application use cases depend on ports; SQL, S3, search and MongoDB adapters implement them. `src/setup` wires Dishka dependencies and owns background relay lifetimes. Endpoint packages are separated by operation.

## API

Public paths below include the Nginx prefix. They require a Bearer token and effective permissions.

| Method and route | Behavior |
| --- | --- |
| `POST /api/assets?filename=...` | Upload raw file bytes with the appropriate Content-Type |
| `GET /api/assets` | Owner-scoped catalogue; optional `query` for filename search |
| `GET /api/assets/{id}` | Asset lifecycle and original metadata |
| `GET /api/assets/{id}/content` | Original; `preview=true` requests the preview |
| `GET /api/assets/{id}/metadata` | Typed MongoDB technical analysis, or null if not available |
| `DELETE /api/assets/{id}` | Remove the asset and enqueue asynchronous binary/document/search cleanup |

Uploads accept JPEG, PNG, WebP, GIF, PDF and text, up to 20 MiB. Personal reads require ownership. Shared files require live workspace membership; the uploader has no implicit access after removal. Global management permissions never bypass these checks. `assets:delete` is separate from upload/read permissions.

`POST /internal/assets/{id}/processing-result` is private to the Docker network and requires the worker credential. It accepts terminal results idempotently. Analysis and lifecycle state commit together. A permanently purged asset cannot be recreated by a late callback; processing may finish while an asset is recoverable in trash.

## MongoDB analysis

The `assetflow.analyses` collection uses the revision UUID string as `_id` (revision one retains the original asset UUID). Its `analysis` object includes schema/processor versions, SHA-256, original size and media type, plus image or text-specific fields. This is a technical summary, not stored file contents. Existing already-processed assets are not backfilled.

The SQL `metadata_outbox` stores either a typed serialized analysis or a deletion intent. A relay locks rows, performs idempotent MongoDB replacement/deletion, then removes the SQL intent. Failed writes leave the intent for retry. Canonical authorization happens before any document read. See [the design](../docs/document-store.md) for deletion ordering and failure boundaries.

## Failure behavior

- Broker failures retain processing intents until publisher confirmation.
- Search failures do not block the unfiltered catalogue; search returns temporary unavailability.
- MongoDB failures retain projection intents; analysis reads return `503` rather than pretending no document exists.
- Deletion immediately removes the authoritative asset. MongoDB/search/S3 cleanup follows asynchronously.
- S3 upload happens before the SQL commit; an interrupted handoff can leave an orphan. An automated reconciler is future work.
- The current SQL repository locks individual assets during reads/updates. This simplifies callback/deletion ordering but is not tuned for high read concurrency.

## Configuration

Compose supplies `ASSET_SERVICE_DATABASE_URL`, `ASSET_SERVICE_BROKER_URL`, `ASSET_S3_*`, `ASSET_AUTH_URL`, `ASSET_WORKER_TOKEN`, `ASSET_SEARCH_URL`, `ASSET_SEARCH_PASSWORD` and `ASSET_MONGO_URL`. The MongoDB credential has access only to its application database. Elasticsearch currently uses the local deployment's `elastic` credential; a production deployment should provision a least-privilege index-specific principal.

`LOG_FORMAT`, `LOG_LEVEL`, `OTEL_EXPORTER_OTLP_ENDPOINT` and `OTEL_SDK_DISABLED` control logging and telemetry. [Observability details](../docs/observability.md).

## Checks

From this directory:

```powershell
uv sync --frozen
uv run ty check src tests
uv run mypy src tests
uv run ruff check src tests
uv run ruff format --check src tests
uv run pytest -q
$env:RUN_CONTAINER_TESTS = '1'
uv run pytest tests/integration -q
```

Container tests validate real MongoDB replacement/deletion and PostgreSQL outbox retention after an injected document-store outage, followed by successful retry. Unit tests cover ownership, metadata validation and telemetry privacy. `utilites/smoke.py`, run from the repository root with the auth environment, validates upload → processing → MongoDB read through the live gateway and denial to a different owner.

## Team collaboration

The collaboration context owns workspaces, scoped roles, invitations and collections in this service's PostgreSQL database. Asset registration, collection binding and outbox scheduling commit together. See [collaboration architecture and API](../docs/collaboration.md) for role matrices, concurrency guarantees, migration details and a complete walkthrough.

## Versions and trash

The asset aggregate owns immutable original revisions and a current content projection. `asset_versions` stores typed snapshots; processing and cleanup outboxes carry `version_id`. A local retention scheduler moves expired histories to durable worker cleanup after 30 days. UI, permissions, migration order, limitations and endpoint contracts are documented in [versions and recovery](../docs/versions.md). Upgrade workers before enabling version uploads.
