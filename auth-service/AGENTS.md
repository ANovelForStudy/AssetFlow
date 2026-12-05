# Identity service

This guide applies to `auth-service/`. The FastAPI service owns accounts, credentials, OAuth grants, browser sessions and global roles. PostgreSQL stores authoritative identity and grant state. Valkey stores expiring browser and provider transactions and login rate limits. Workspace roles and asset ownership belong to `asset-service`.

## Where to make changes

- `src/setup/app.py` registers FastAPI routers. Add or update operation-specific `endpoint.py` and `schemas.py` files in `src/presentation/http/`. Request dependencies and cookie handling live in `dependencies.py` and `cookies.py` there.
- `src/contexts/identity/`, `oauth/`, `access_control/` and `user/` contain the use cases, rules and ports. Keep application code dependent on ports and keep FastAPI, SQLAlchemy and other adapters out of domain code. `pyproject.toml` defines the import contracts.
- `src/infrastructure/persistence/` implements identity, grant, federation and administration storage. Keep model changes paired with an Alembic migration in `alembic/versions/`. The Compose `auth-migrate` job runs migrations and seeds system roles through `src/setup/bootstrap.py` before the API starts.
- `src/infrastructure/security/` implements browser state and JWT signing. `src/infrastructure/federation/` handles provider exchanges and validation. Runtime configuration lives in `src/setup/settings/`.

## Contracts to preserve

- Browser authorization uses single-use codes, an exact registered redirect URI and PKCE S256. Keep refresh credentials opaque and hashed in storage, rotate them on use and preserve the session-family revocation committed when a consumed credential is replayed. Preserve Origin and CSRF checks on cookie-authenticated mutations.
- `/session/me` checks the active session and resolves current permissions from storage. Asset-service relies on this response to enforce revocations and role changes immediately. Coordinate response changes with `../asset-service/src/presentation/security.py` and `../frontend/composables/use-session.ts`. Nginx exposes the auth routes under `/api/auth/`.
- Preserve the system role definitions, the guard against self-role changes and the last-admin check. Keep role assignments serialized where the last-admin invariant is enforced. Federated identities are keyed by provider and subject, and matching email alone must never link an existing account.
- Keep passwords, tokens, auth codes, cookies and signing material out of logs and committed fixtures. Use the [local bootstrap instructions](README.md) for test credentials and explicit administrator provisioning.

## Checks

Run from this directory with Python 3.13 and uv.

```powershell
uv sync --locked
uv run pytest tests/unit -q
uv run lint-imports
pwsh -NoProfile -File ../utilites/check.ps1 -Service auth-service
```

For grant redemption, refresh rotation or role persistence changes, start Docker and run `$env:RUN_CONTAINER_TESTS = '1'` followed by `uv run pytest tests/integration -q`. See [CI checks](../docs/ci.md) and the [Compose quick start](../README.md#run-locally) for cross-service validation.
