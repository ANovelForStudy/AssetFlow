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

## Security and persistence review

- Keep Argon2 password hashing and the existing credential verification
  boundary. Review all login or registration changes for rate-limit behavior,
  predictable public errors, and leakage through logs or telemetry.
- For OAuth and federation changes, validate the registered client and redirect
  URI, one-time code redemption, PKCE, and the provider state/nonce rules as
  applicable. Preserve open redirect restrictions and the distinction between
  local grants and external identities. Verify cookie lifecycle and logout
  alongside frontend session restoration when cookie behavior changes.
- Treat refresh rotation and replay-triggered family revocation as storage
  invariants. Exercise concurrent redemption and repeated use against real
  PostgreSQL when changing grant persistence or transaction boundaries.
- For authorization changes, cover a permitted request, a denied request, and
  the effect of revocation or role changes on an already issued session. Review
  the last-admin invariant with real concurrent database transactions if
  changing its locking or query.
- Pair model changes with a forward Alembic revision. Verify upgrades against
  a disposable PostgreSQL database and keep system role bootstrap repeatable.
  Use the local provisioning flow for demo and administrator accounts.

## Service validation

Follow the [repository checks](../AGENTS.md#required-checks) with
`-Service auth-service` and include `alembic` in Ruff lint and format targets.
Use `tests/unit/test_access_tokens.py` and `tests/unit/test_login_workflow.py`
for token and login behavior. Look under `tests/unit/contexts/` for PKCE,
RBAC and password hashing. Run the relevant real persistence scenarios when
changing grants, token rotation, role administration, or migrations.

```powershell
$env:RUN_CONTAINER_TESTS = '1'
uv run pytest tests/integration/test_grants.py -q
```

Coordinate consumer verification through the [CI guide](../docs/ci.md) and
[Compose quick start](../README.md#run-locally).
