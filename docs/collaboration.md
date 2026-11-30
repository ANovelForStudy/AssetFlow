# Team workspaces and shared collections

AssetFlow supports two explicit ownership scopes: a personal library and a team
workspace. Existing files remain personal after migration. Uploading from a
collection creates a workspace-owned file; `owner_id` records its uploader but
does not grant continuing access after their membership is removed.

## Try the complete workflow

1. Sign in with a regular `member` account. Choose **Team workspaces** in the
   navigation and create a workspace. You become its owner without database edits
   or a system administrator account.
2. Create a collection, such as **Brand assets**. Its access policy is inherited
   from the workspace.
3. Create an invitation for an editor or viewer. Copy the link immediately and
   send it privately. Links are displayed only once and expire after 48 hours.
4. Open the link in a different browser profile. Sign in or register, then choose
   **Accept invitation**. The invitation survives the login redirect in browser
   session storage and is cleared after successful acceptance.
5. As an editor, open the collection and upload a file. As a viewer, search for it,
   open its card and download it. Upload and deletion controls are unavailable to
   viewers; direct API calls are also rejected.
6. As the owner, change the participant's role or remove them. Subsequent requests
   use live membership, including requests to files they uploaded themselves.
   The browser refreshes membership periodically. Already downloaded content
   cannot be recalled.

The members list displays the username captured when joining, alongside a stable
user identifier where needed. Renaming an identity does not currently refresh
that display snapshot. No auth-service database is queried by asset-service.

## Role matrix

| Action | Owner | Admin | Editor | Viewer |
| --- | --- | --- | --- | --- |
| List collections, read, search and download | Yes | Yes | Yes | Yes |
| Create collections and upload/delete shared assets | Yes | Yes | Yes | No |
| Invite editors/viewers and manage those memberships | Yes | Yes | No | No |
| Invite or manage administrators | Yes | No | No | No |
| Revoke invitations | Yes | Yes | No | No |
| Change/remove the owner | No | No | No | No |

Workspace roles are resource-scoped grants, independent of global account roles.
A global `viewer` may therefore be explicitly invited as a workspace editor.
Global permissions still control personal-library operations and the ability to
create workspaces (`assets:upload`). A global `admin` has **no implicit access** to
another person's private files or to workspaces they have not joined. The legacy
`assets:manage` permission is retained for compatibility but no longer bypasses
resource authorization. Account/session revocation in auth-service still applies
to every request.

## Invitations

Invitations are bearer capabilities, not email-bound invitations: any authenticated
account possessing the link can redeem it. Only the SHA-256 digest of a random
256-bit token is stored. Tokens are in the URL fragment, so they are not sent in
the initial HTTP URL or gateway access logs. Acceptance sends the token in an
authenticated POST body. It never happens automatically on opening the link.

Redemption is single-use and transactional. PostgreSQL locks the workspace before
rechecking expiration/consumption and adding membership. Concurrent acceptances
cannot add two users. Existing members cannot redeem another invitation to change
their role; administrators must change the membership explicitly. Unused links
can be revoked in the workspace UI. Email delivery and verified-email binding are
not implemented.

## Architecture and consistency

The `collaboration` bounded context lives inside asset-service. It owns workspace,
membership, invitation, collection and asset-binding records in the service's
PostgreSQL database. It exposes application ports and use cases; SQLAlchemy and
Litestar remain adapters. Endpoint packages separate request contracts from HTTP
orchestration. Identity remains owned by auth-service, which supplies the verified
subject and username through its existing API.

There is one binding per shared asset and no binding for a personal asset.
Collection creation, membership changes and invitation redemption are transactional.
Registration commits the asset, collection binding and processing/search outbox
intent together. Existing worker messages and MongoDB analysis documents require
no new tenant identifiers: all public reads are authorized by asset-service.

Workspace-row locks serialize membership changes with authorized operations.
An already authorized request may finish before removal commits; requests after
that commit observe the new membership. Roles are not copied into JWT claims or
the search index. This avoids waiting for token expiry or search reindexing to
revoke access. The coarse lock deliberately favors clear correctness over high
per-workspace concurrency in this local project.

Search obtains an SQL allowlist before Elasticsearch ranking/pagination and
rechecks result existence and collection binding in SQL. Personal searches exclude
shared files, including files uploaded by the current user. Search remains a
filename-prefix projection and may lag after upload. This version supports up to
10,000 searchable files per scope and explicitly rejects larger search scopes;
it does not silently truncate the authorization list. Normal personal listing is
independent of that search bound. Collection listing currently shares the bounded
catalogue workflow. A future larger-scale design can project collection identifiers
while retaining live SQL membership authorization.

Collection-specific ACL exceptions, moving existing personal files into a collection,
ownership transfer, workspace/collection deletion, audit history and configurable retention are
outside this increment. Collections intentionally inherit workspace access. File
deletion moves the asset to a 30-day trash. Workspace owners/admins can recover or permanently purge it; see [versions and recovery](versions.md).

## API

All routes below are relative to `/api/assets` through Nginx and require a bearer
token. Collection and workspace IDs never replace membership checks.

| Method | Path | Purpose |
| --- | --- | --- |
| GET / POST | `/workspaces` | List memberships / create with `{ "name": "Design" }` |
| GET / POST | `/workspaces/{id}/collections` | List / create a collection |
| GET | `/workspaces/{id}/members` | List members and scoped roles |
| PUT | `/workspaces/{id}/members/{user_id}` | Set `{ "role": "editor" }`; `null` removes a member |
| GET / POST | `/workspaces/{id}/invitations` | List invitation state / issue with `{ "role": "viewer" }` |
| DELETE | `/workspaces/{id}/invitations/{invitation_id}` | Revoke a link |
| POST | `/invitations/accept` | Redeem `{ "token": "..." }` |
| GET | `/collections/{id}/assets?query=brand&limit=50&offset=0` | Search/list within a collection |
| POST | `?filename=brand.png&collection_id={id}` | Upload the raw file body into a collection |
| GET | `/{asset_id}/permissions` | Effective actions for the file detail UI |

The existing detail/content/metadata/deletion endpoints work for either scope.
The API rejects unauthorized access even when users construct URLs themselves.

## Migration and validation

Alembic revision `0005_collaboration` extends `0004` without changing existing asset
records. Compose startup or the Helm migration Job applies it before the new
application starts. Use a new image tag when updating Minikube; see
[the Kubernetes guide](kubernetes.md). Do not downgrade this schema after creating
shared files: dropping bindings would change their authorization meaning.

From `asset-service`, run the usual type/lint checks and `uv run pytest tests/unit`.
Set `RUN_CONTAINER_TESTS=1` and run
`uv run pytest tests/integration/test_collaboration.py` to exercise real PostgreSQL
concurrent acceptance, outbox/binding persistence and cross-collection filtering.

Against the local gateway, from the repository root:

```powershell
uv run --project auth-service python utilites/collaboration.py
```

Run this after the gateway and Elasticsearch have finished starting. Following a
Minikube cold start, basic asset operations may become available before the search
index recovers; a search request then returns `503` and the smoke deliberately
fails instead of masking an unavailable dependency. Once the cluster is ready,
rerun the smoke. With Kubernetes, check
`kubectl --context assetflow -n assetflow get pods` first.

The smoke creates three test accounts and a workspace, exercises editor/viewer
permissions, search and access revocation, then deletes its uploaded file. Accounts,
workspace metadata and invitations remain for inspection. Run only against the local
development deployment. Frontend unit tests cover workspace capability controls.


## Workspace activity

Owners and administrators have the workspace-scoped `audit:read` permission.
Open **Team workspaces**, choose a workspace, then select **Activity** to
filter by event or actor, including former members from their activity rows.

The journal records collection asset uploads, trash moves, restorations and
explicit permanent deletions. It also records invitation creation and acceptance,
member role changes, and member removals. Each row keeps a snapshot of the
actor and the affected resource. Private assets and invitation tokens are
outside the journal. Activity starts when the schema is deployed.

`GET /api/assets/workspaces/{workspace_id}/activity` accepts optional
`actor_id`, `action`, `limit` (1вЂ“100) and `before` query parameters. Use the
response's `next_cursor` as `before` with the same filters. Server-side
access checks use current workspace membership on every request.
