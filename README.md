# AssetFlow

[![GitLab pipeline](https://gitlab.com/asset-flow/assetflow/badges/develop/pipeline.svg)](https://gitlab.com/asset-flow/assetflow/-/pipelines?ref=develop)
[![Python line coverage](https://gitlab.com/asset-flow/assetflow/badges/develop/coverage.svg)](https://gitlab.com/asset-flow/assetflow/-/pipelines?ref=develop)
[GitLab project](https://gitlab.com/asset-flow/assetflow)

AssetFlow is a personal and team media catalogue with asynchronous previews and permission-based access. Upload an image or document, track processing, and retrieve the original or its preview from one browser workspace.

This is a **personal engineering project**, built to explore service boundaries, identity, asynchronous delivery and operating a small distributed system. It is intentionally small in product scope and explicit about its limitations. The goal is reviewable engineering decisions and executable failure scenarios, not a claim of production readiness.

## Why this project exists

A small team needs a searchable place for reference images and documents, with consistent previews and controlled downloads. AssetFlow provides that core workflow: authenticate, upload, process in the background, inspect the catalogue, download and delete. It avoids tying the HTTP request lifetime to image processing. Technical analysis is exposed by an authorized API for future asset inspectors and validation workflows.

For a code review, useful starting points are the refresh-token replay tests, permission-based UI, SQL outboxes, ownership checks on search results, worker retry handling and MongoDB projection. They demonstrate tradeoffs around consistency and security, including where guarantees stop. Team workspaces now provide shared collections, scoped roles and revocable single-use invitations. Quotas, audit history and operational hardening remain future work.

### Reading map

- [Identity service](auth-service/README.md): OAuth, sessions, JWT and permission administration.
- [Asset service](asset-service/README.md): authoritative lifecycle, storage and projections.
- [Worker service](worker-service/README.md): explicit RabbitMQ processing and technical analysis.
- [Frontend](frontend/README.md): browser authentication, permission-aware views and checks.
- [Team collaboration](docs/collaboration.md): workspace roles, invitations, collection ownership and a hands-on walkthrough.
- [Document storage design](docs/document-store.md): MongoDB ownership and consistency.
- [GitLab CI](docs/ci.md): checks, test reports and container image publication.
- [Observability](docs/observability.md): instrumentation, safe attributes and the next monitoring steps.

## Run locally

Install Docker with Compose, Python 3.13 and uv. Run from the repository root:

Use Linux containers in Docker Desktop. Allow several GiB of memory for PostgreSQL, Elasticsearch, Kibana, MongoDB and the application replicas; 8 GiB available to Docker is a practical starting allocation, not a measured minimum. Bun is needed only for frontend development outside Docker. All commands below assume the repository root unless stated otherwise.

```powershell
uv run --project auth-service python utilites/bootstrap.py
docker compose -f infrastructure/compose/compose.yaml up -d --build
```

Open **http://localhost:8080** and register an account. The bootstrap utility generates deployment secrets and an RSA signing key only when they do not already exist. Keep `.local/` and `infrastructure/compose/.env` private; both are ignored by Git. Named Docker volumes retain data across restarts.

Create the first administrator using a separate, unused email address. The command prompts for a password without echoing it:

```powershell
docker compose -f infrastructure/compose/compose.yaml exec auth-service python -m src.setup.bootstrap --admin-email admin@example.com
```

Sign in as that administrator to create custom roles and assign roles to users. System roles are protected. An administrator cannot change their own role assignments or remove the last administrator.

For manual role testing, explicitly create three new local accounts with one prompted password:

```powershell
docker compose -f infrastructure/compose/compose.yaml exec auth-service python -m src.setup.bootstrap --demo-prefix demo
```

This creates `demo.viewer@example.com`, `demo.member@example.com` and `demo.admin@example.com`. Existing identities are never overwritten or promoted; choose a different prefix for another test set. The command is not run automatically on startup and has no default password. Use these accounts only in local development.

## Components

| Component | Responsibility |
| --- | --- |
| auth-service · FastAPI | Accounts, Argon2id passwords, browser sessions, OAuth grants, JWT, RBAC, external identities |
| asset-service · Litestar | Ownership checks, upload/download, metadata, transactional processing outbox |
| worker-service · aio-pika | RabbitMQ deliveries, bounded retries, image processing, authenticated result callbacks |
| Nuxt / Vue / Tailwind | Login, registration, asset library, previews, role and user administration |
| Nginx | Static frontend and same-origin API gateway on port 8080 |
| PostgreSQL | Separate auth and asset databases with separate credentials and migrations |
| SeaweedFS | Private local S3 storage for originals and previews |
| RabbitMQ | Durable processing, delayed retry and dead-letter queues |
| Valkey | Expiring browser/OAuth transactions and login rate limits |
| MongoDB Community 8.0 | Versioned, typed technical analysis documents owned by asset-service |
| Elasticsearch / Kibana 9.5.6 | Filename search projection and administrator exploration UI |
| OpenTelemetry Collector | Route application traces to Jaeger and expose metrics for Prometheus |
| Jaeger / Prometheus / Grafana | Persistent local traces, retained metrics and a provisioned service dashboard |

```mermaid
flowchart LR
    Browser --> Nginx
    Nginx --> Auth[auth-service]
    Nginx --> Assets[asset-service]
    Auth --> AuthDB[(Auth PostgreSQL)]
    Auth --> Valkey
    Assets --> Auth
    Assets --> AssetDB[(Asset PostgreSQL + outboxes)]
    Assets --> S3[SeaweedFS S3]
    AssetDB --> Relay[Asset relays]
    Relay --> RabbitMQ
    Relay --> Mongo[(MongoDB analyses)]
    Relay --> ES[(Elasticsearch)]
    RabbitMQ --> Worker[worker-service]
    Worker --> S3
    Worker -->|authenticated callback| Assets
    Kibana --> ES
    Auth -. OTLP .-> Collector
    Assets -. OTLP .-> Collector
    Worker -. OTLP .-> Collector
    Collector --> Jaeger
    Prometheus --> Collector
    Grafana --> Prometheus
    Grafana -->|Trace links| Jaeger
```

Each application owns its data. Worker has no database credentials. MongoDB and Elasticsearch are accessed only by asset-service and administrative tools, never directly by the frontend. SQL remains authoritative for permissions, ownership and asset existence. The diagram's relays run inside asset-service, not as additional microservices.

One Nginx instance serves the SPA and routes API requests. This deployment does not need a second proxy or a separate gateway control plane. Databases, S3, Valkey and service ports are internal. RabbitMQ management is available on `127.0.0.1:15672` using the generated credentials.

## Authentication and permissions

The first-party browser client uses authorization code with mandatory PKCE S256 and an exact registered redirect URI. Access tokens are RS256 JWTs valid for five minutes and held in browser memory. Refresh tokens are opaque, hashed in PostgreSQL, rotated on use and stored only in HttpOnly cookies. Reusing a consumed refresh token revokes its entire session. Session lifetime is seven days.

Cookie-authenticated mutations require matching Origin and CSRF cookie/header values. Access-token verification checks signature, algorithm, issuer, audience, purpose and required time claims. The asset service asks auth-service for the current principal, so revocations and role changes take effect without waiting for JWT expiry. This deliberately makes auth availability part of protected asset requests.

| Permission | Capability |
| --- | --- |
| `assets:read` | List and download owned assets and previews |
| `assets:upload` | Upload a new asset |
| `assets:delete` | Move an owned asset to trash; restore or permanently purge it |
| `assets:manage` | Legacy capability; no longer bypasses resource ownership or workspace membership |
| `users:read` / `users:manage` | List users / assign their roles |
| `roles:read` / `roles:manage` | List roles / create or edit custom roles |

New users receive `member` (`assets:read`, `assets:upload`, `assets:delete`). `viewer` grants read access; `admin` grants all implemented permissions. Personal catalogues remain private. Shared collection access uses live workspace membership, independently of global roles. Global administrators cannot read other users' files without a workspace grant. Open **Team workspaces** to create a team, invite members and upload into shared collections; see [the complete workflow](docs/collaboration.md).

The interface uses effective permissions, including custom roles, for upload/delete actions and administration. It displays the signed-in roles and refreshes permissions on window focus and every 30 seconds; API authorization is checked on every protected request. Query caches are cleared on logout. A viewer with no private files has an empty personal library and can access collections through workspace invitations.

### Library and search

Choose large, medium, small or table view, sorting and theme in the library. Preferences are stored per account in this browser; they do not synchronize across devices. Sorting currently applies to the returned page of up to 100 assets.

Elasticsearch provides filename prefix search scoped to the personal library or an authorized shared collection. SQL allowlists are applied before search pagination. It does not search document contents yet. Search updates use a separate PostgreSQL transactional outbox and may take a few seconds to appear. Results are rechecked against PostgreSQL ownership and existence before returning them. The unfiltered library remains available when Elasticsearch is down; search reports temporary unavailability. Existing assets are queued for indexing on startup. Elasticsearch is private to the Docker network, uses a generated password and a 512 MiB heap with a 1.5 GiB container memory limit.

Deletion now moves the whole asset history to a 30-day trash. Owners can restore personal files; workspace owners/admins can restore collection files. Permanent deletion or retention expiry atomically removes metadata and schedules cleanup for every revision. Workers retry transient cleanup failures without the processing retry cutoff. Deleted assets are excluded from API results immediately, even while search cleanup is pending. See [file versions, recovery and deployment compatibility](docs/versions.md).

### GitHub and Google

Both provider adapters are implemented. Register OAuth applications with the providers, then add the following values to `infrastructure/compose/.env`:

```dotenv
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
```

Register these exact callback URLs:

```text
http://localhost:8080/api/auth/providers/github/callback
http://localhost:8080/api/auth/providers/google/callback
```

Recreate auth-service after changing configuration. Provider buttons are disabled and marked as not configured until both credentials are present. GitHub uses authorization code with PKCE and requires a verified primary email. Google uses OIDC with signature, issuer, audience, expiry and nonce validation. Existing accounts are **not automatically linked by email**. Provider sign-in requires real credentials and has not been verified against a live provider account in this repository's local smoke test.

Protocol references: [GitHub OAuth](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps), [Google OIDC](https://developers.google.com/identity/openid-connect/openid-connect), [OAuth security best current practice](https://www.rfc-editor.org/rfc/rfc9700.html).

## Processing and failure handling

Uploads support JPEG, PNG, WebP, GIF, PDF and plain text, from 1 byte to 20 MiB. Images receive aspect-preserving WebP thumbnails with EXIF orientation applied. Documents currently receive a format icon, not a rendered PDF page or extracted text.

The asset and its processing event are committed in the same PostgreSQL transaction. A relay locks outbox batches with `SKIP LOCKED`, publishes with broker confirmation and removes confirmed rows. Delivery is at least once. Worker results are idempotent; generated preview keys are deterministic. The worker acknowledges only after processing or confirmed retry publication. Transient failures receive three delayed retries, and malformed or undeliverable work is parked in `asset.process.dead`.

S3 upload precedes the metadata transaction. An interrupted upload/metadata handoff can leave an unreferenced original; automated orphan reconciliation is not implemented. No distributed transaction or SAGA is claimed for that boundary.

Application logs use Loguru JSON with service name and active trace/span IDs. Nginx logs request IDs, paths and timings without query strings. OTel exports HTTP spans, worker delivery spans and basic metrics through the Collector. Jaeger stores traces locally for 72 hours; Prometheus retains metrics for up to 15 days with a 2 GB retention-size limit. Grafana automatically provisions the Prometheus source and the AssetFlow overview dashboard, with browser links to Jaeger traces. See the [monitoring and Jaeger walkthrough](docs/observability.md). Log shipping remains future work. A local Kubernetes deployment is available through the Helm charts below.

## Technical metadata in MongoDB

Newly processed assets receive a SHA-256 digest, original byte count, MIME type and schema/processor versions. Images add original pixel dimensions, format and mode; UTF-8 text adds character and line counts. PDF currently receives generic metadata only. File contents, EXIF GPS and OCR text are not stored in these documents.

`GET /api/assets/{id}/metadata` requires the same asset read permission and ownership checks as downloads. It returns the typed analysis, `null` while no analysis is available, or `503` if MongoDB cannot be reached. Assets processed before this feature are not automatically reprocessed; re-upload a file to try the new pipeline. The library UI does not yet include an analysis inspector.

The callback commits asset state and a document projection intent in **one PostgreSQL transaction**. A relay upserts MongoDB by asset ID and removes the intent only after success. Deletion stages a null-body cleanup intent. Mongo outages delay projection but do not discard the accepted analysis. This is eventual consistency with at-least-once, idempotent writes, not a cross-database transaction. Detailed reasoning is in [the design note](docs/document-store.md).

MongoDB uses the [official Docker image](https://hub.docker.com/_/mongo). Community Server is **SSPL, source-available, not OSI-approved open source**. The [vendor licensing FAQ](https://www.mongodb.com/legal/licensing/server-side-public-license/faq) distinguishes using MongoDB inside an application from offering MongoDB itself as a service. This local application uses the former model. Redistributing or offering a hosted database service requires its own license assessment. FerretDB was not needed as an image fallback.

## Local administration

| Interface | Address | Login |
| --- | --- | --- |
| Application | http://localhost:8080 | Registered or explicitly provisioned account |
| SeaweedFS administration | http://localhost:12535 | `assetflow` / `WEED_ADMIN_UI_PASSWORD` |
| RabbitMQ management | http://localhost:15672 | `assetflow` / `RABBITMQ_PASSWORD` |
| Kibana | http://localhost:5601 | `elastic` / `ELASTIC_PASSWORD` |
| Grafana | http://localhost:3000 | `admin` / `GRAFANA_ADMIN_PASSWORD` |
| Prometheus | http://localhost:9090 | Loopback only; no authentication |
| Jaeger | http://localhost:16686 | Loopback only; no authentication |

Passwords are generated in `infrastructure/compose/.env`; read them locally and do not paste that file into issues or commit it. Admin interfaces bind to loopback. These infrastructure logins are separate from application accounts and expose privileged data; they do not apply the application's per-user filtering.

### Explore Elasticsearch with Kibana

Kibana and Elasticsearch use the same version. The one-shot `kibana-init` service provisions the built-in `kibana_system` password. That identity is for the Kibana server, not browser login. Use `elastic` for this local administrator UI.

Kibana has a 1.5 GiB Node heap and a 2 GiB container limit. Its healthcheck waits for the status API, including first-run migrations.

1. Sign in at http://localhost:5601. Initial startup can take a minute or more.
2. Open **Discover**, create a data view matching `assetflow-assets-v1`, and choose **no time field**. Upload a file first if the index is not present.
3. Inspect filename, owner and asset identifiers. This index is not document-content search.
4. In **Dev Tools**, try:

```http
GET _cluster/health
GET assetflow-assets-v1/_mapping
GET assetflow-assets-v1/_search
{
  "size": 10,
  "query": { "match_all": {} }
}
```

Kibana is an exploration and management UI here. Historical cluster monitoring dashboards and a metrics collector for Elasticsearch are not configured by this change.

### Inspect MongoDB

MongoDB has no host port. Enter its shell, then provide the generated application password at the prompt:

```powershell
docker compose -f infrastructure/compose/compose.yaml exec mongodb mongosh assetflow --username assetflow --authenticationDatabase assetflow --password
```

```javascript
db.analyses.findOne()
db.analyses.countDocuments({})
```

Only asset-service owns this collection. Its application user has `readWrite` on `assetflow`; the separate root password is not given to the application. The initialization script runs only for a new volume. Changing an environment password does not rotate credentials inside an existing MongoDB volume; update the database user deliberately before updating the application's environment.

### Routine operations

```powershell
docker compose -f infrastructure/compose/compose.yaml ps
docker compose -f infrastructure/compose/compose.yaml logs --tail 100 asset-service worker-service
docker compose -f infrastructure/compose/compose.yaml logs --tail 50 otel-collector
docker compose -f infrastructure/compose/compose.yaml up -d --build
docker compose -f infrastructure/compose/compose.yaml stop
docker compose -f infrastructure/compose/compose.yaml start
```

Use `up -d --build` after code or environment changes; `start` only starts existing containers. Do not delete named volumes to troubleshoot routine failures. Auth migrations run in `auth-migrate`; asset migrations run at asset-service startup. Existing data survives image rebuilds. Schema changes need backward-compatible migration planning before attempting rolling multi-version deployments.

If login works but upload does not, inspect asset-service and worker logs, RabbitMQ queue depth and SeaweedFS health. If search is unavailable, inspect Elasticsearch and the SQL `search_outbox`. If metadata remains null, inspect worker callbacks and `metadata_outbox`; do not manually copy documents between stores. If Kibana fails to start, check `kibana-init` and Elasticsearch health. Collector downtime should not block business requests; export errors are logged and queued telemetry is bounded, so telemetry can be lost.

## Local Kubernetes / Minikube

Two Helm charts separate persistent infrastructure from application rollouts. Migration Jobs run before application releases; secrets are prepared outside Helm; private Services, probes, per-container resources and retained PVCs support a reproducible single-node development environment. This is not a production HA deployment.

Start with the [complete Kubernetes guide](docs/kubernetes.md) or the [Russian beginner walkthrough](docs/kubernetes.ru.md). They explain Pods, Deployments, StatefulSets, Services, Helm, migrations, storage, image updates, diagnostics and safe shutdown.

```powershell
pwsh -File utilites/minikube.ps1 start
pwsh -File utilites/minikube.ps1 prepare
pwsh -File utilites/minikube.ps1 images -Build
pwsh -File utilites/minikube.ps1 deploy
pwsh -File utilites/minikube.ps1 forward
```

Stop Compose first to free memory and localhost ports. Kubernetes uses independent data; it does not migrate existing Compose accounts or assets. Default access remains localhost:8080. Kibana is optional and disabled in the memory-conscious default profile. No ingress controller is installed automatically.

## Development and checks

```powershell
./utilites/check.ps1
$env:RUN_CONTAINER_TESTS = '1'
uv run --project auth-service pytest auth-service/tests/integration -q
uv run --project asset-service pytest asset-service/tests/integration -q
uv run --project auth-service python utilites/smoke.py
uv run --project auth-service python utilites/observability.py
```

See [the testing guide](docs/testing.md) for the pre-push hook, coverage and markers, Testcontainers, Playwright, mutation testing, and a bounded local stress check.

Frontend commands, from `frontend/`:

```powershell
bun install --frozen-lockfile
bun --bun node_modules/nuxt/bin/nuxt.mjs prepare
bun --bun node_modules/vitest/vitest.mjs run
bun --bun node_modules/nuxt/bin/nuxt.mjs typecheck
bun run format:check
```

Local HTTP uses cookies without `Secure`. A deployment outside localhost must configure HTTPS, secure cookies and its own origin/issuer/callback URLs. There is one active signing key; automatic signing-key rotation, email verification, password recovery and MFA are not included in this version.

## Repository and engineering choices

The monorepo contains independently locked Python environments and deployable service images. Application use cases depend on ports; infrastructure adapters implement those ports; composition roots wire dependencies. HTTP endpoint packages separate request/response schemas from orchestration. Domain objects carry lifecycle invariants. The worker duplicates the small versioned wire contract instead of importing another service's internal domain package.

- PostgreSQL owns invariants and transactional intent; MongoDB practices schema-varying technical documents; Elasticsearch is a search projection. For this workload, PostgreSQL JSONB could replace MongoDB with less operational complexity. The separate store is a deliberate learning and extensibility choice.
- Direct aio-pika keeps acknowledgements, retry queues and publisher confirms visible. There is no Celery task abstraction.
- SeaweedFS provides local S3 semantics without coupling domain code to its deployment mode.
- One Nginx provides a sufficient same-origin gateway for three services. A second gateway would currently add configuration without a necessary product capability.
- Outbox relays address specific dual-write boundaries. No SAGA or exactly-once delivery is claimed. An explicit compensation/reconciliation workflow should be added only with a business process that needs it.
- Unit tests cover behavior and access boundaries; container tests cover selected real persistence behavior; the smoke test covers the deployed path. They are not load tests or a complete security audit.

## Next useful increments

1. Audit trails, configurable retention policies and storage quotas for shared collections.
2. An analysis inspector, PDF page rendering/text extraction and metadata filters.
3. Quotas, malware scanning, upload reconciliation and a controlled retry/reprocess operation.
4. Expand telemetry with processing outcomes, dependency spans, queue/outbox lag, log shipping and operational alerts.
5. Kubernetes recovery exercises, ingress/TLS, measured scaling and CI image delivery.

These are roadmap items, not implemented features. Infrastructure image tags and application lockfiles are explicit; automated update and vulnerability-management workflows remain an operational improvement area.

### Versioned content and recovery

Asset cards keep stable URLs while their originals evolve. Each revision retains its uploader, timestamp, processing outcome, preview and technical analysis. Upload a revision from an asset card, select a ready revision as current, or recover a deleted history from **Trash**. Shared collection recovery is restricted to workspace owners/admins. [Read the lifecycle design and API reference](docs/versions.md).
