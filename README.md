# AssetFlow

AssetFlow is a private media catalogue with asynchronous previews and permission-based access. Upload an image or document, track processing, and retrieve the original or its preview from one browser workspace.

## Run locally

Install Docker with Compose, Python 3.13 and uv. Run from the repository root:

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

One Nginx instance serves the SPA and routes API requests. This deployment does not need a second proxy or a separate gateway control plane. Databases, S3, Valkey and service ports are internal. RabbitMQ management is available on `127.0.0.1:15672` using the generated credentials.

## Authentication and permissions

The first-party browser client uses authorization code with mandatory PKCE S256 and an exact registered redirect URI. Access tokens are RS256 JWTs valid for five minutes and held in browser memory. Refresh tokens are opaque, hashed in PostgreSQL, rotated on use and stored only in HttpOnly cookies. Reusing a consumed refresh token revokes its entire session. Session lifetime is seven days.

Cookie-authenticated mutations require matching Origin and CSRF cookie/header values. Access-token verification checks signature, algorithm, issuer, audience, purpose and required time claims. The asset service asks auth-service for the current principal, so revocations and role changes take effect without waiting for JWT expiry. This deliberately makes auth availability part of protected asset requests.

| Permission | Capability |
| --- | --- |
| `assets:read` | List and download owned assets and previews |
| `assets:upload` | Upload a new asset |
| `assets:delete` | Delete an owned asset and schedule original/preview cleanup |
| `assets:manage` | Access another owner's asset by its identifier, together with `assets:read` |
| `users:read` / `users:manage` | List users / assign their roles |
| `roles:read` / `roles:manage` | List roles / create or edit custom roles |

New users receive `member` (`assets:read`, `assets:upload`, `assets:delete`). `viewer` grants read access; `admin` grants all implemented permissions. Sharing is not implemented. Catalogue searches remain scoped to the current owner, including for administrators; management permissions allow access to another owner's asset by identifier.

The interface uses effective permissions, including custom roles, for upload/delete actions and administration. It displays the signed-in roles and refreshes permissions on window focus and every 30 seconds; API authorization is checked on every protected request. Query caches are cleared on logout. A viewer with no uploaded files has an empty library until sharing or an import workflow is added.

### Library and search

Choose large, medium, small or table view, sorting and theme in the library. Preferences are stored per account in this browser; they do not synchronize across devices. Sorting currently applies to the returned page of up to 100 assets.

Elasticsearch provides owner-scoped filename prefix search. It does not search document contents yet. Search updates use a separate PostgreSQL transactional outbox and may take a few seconds to appear. Results are rechecked against PostgreSQL ownership and existence before returning them. The unfiltered library remains available when Elasticsearch is down; search reports temporary unavailability. Existing assets are queued for indexing on startup. Elasticsearch is private to the Docker network, uses a generated password and a 512 MiB heap with a 1.5 GiB container memory limit.

Deletion removes metadata and enqueues binary cleanup atomically. Original and preview objects are deleted asynchronously, with bounded retries and dead-letter parking on persistent failure. A preview generated concurrently with deletion is cleaned up when its callback finds the asset missing. Deleted assets are excluded from API results immediately, even while search cleanup is pending.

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

Application logs use Loguru JSON with the service name. Nginx logs request IDs, paths and timings without query strings, avoiding OAuth codes in access logs. Collection by Loki/Vector, OTel, Prometheus and Grafana is deferred, as is Kubernetes.

## Development and checks

```powershell
./utilites/check.ps1
$env:RUN_CONTAINER_TESTS = '1'
uv run --project auth-service pytest auth-service/tests/integration -q
uv run --project auth-service python utilites/smoke.py
```

The check script runs ty, strict mypy, Ruff lint, Ruff formatting and pytest for each Python service. Integration tests use testcontainers with temporary PostgreSQL. The smoke utility exercises the running gateway, PKCE/code replay, RBAC, upload, processing, original/preview download, ownership isolation, filename search, deletion and refresh replay; it creates disposable test accounts and assets in the local deployment.

Frontend commands, from `frontend/`:

```powershell
bun install --frozen-lockfile
bun --bun node_modules/nuxt/bin/nuxt.mjs prepare
bun --bun node_modules/vitest/vitest.mjs run
bun --bun node_modules/nuxt/bin/nuxt.mjs typecheck
bun run format:check
```

Local HTTP uses cookies without `Secure`. A deployment outside localhost must configure HTTPS, secure cookies and its own origin/issuer/callback URLs. There is one active signing key; automatic signing-key rotation, email verification, password recovery and MFA are not included in this version.
