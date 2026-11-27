# File versions and recoverable deletion

AssetFlow keeps an asset's identity and access scope stable while its content evolves.
Uploading a revision does not create another card or change the asset URL. An asset in a
collection continues to inherit that collection's workspace permissions across its entire
history.

## Using the interface

1. Open an asset from your library or a shared collection.
2. In **Version history**, choose **Upload new version**. Supported formats and the
   20 MiB limit are the same as for initial uploads.
3. The existing current file remains downloadable while the new upload is processing.
   A successful result for the latest uploaded revision makes it current automatically.
   A failure leaves the previous current file available and displays the failure on the
   new revision's history entry.
4. Use **Download** or **Metadata** on any history entry to inspect that exact revision.
   **Make current** selects an already-ready revision without copying or processing it again.
5. **Move to trash** hides the entire asset, including every revision, from normal lists,
   search, detail pages and downloads. The UI requests confirmation.
6. Open **Trash** in the navigation for personal files, or **Collection trash** inside a
   shared collection. **Restore all versions** returns the asset to its original scope.
   **Delete permanently** requires a second explicit confirmation and removes all revisions.

History and trash screens are paginated and periodically refresh. The server enforces
permissions independently of button visibility. Old migrated revisions display the
uploader UUID when no historical display name was recorded.

Selecting an older revision does not cancel pending processing: a successful callback for
the latest uploaded revision can still make that revision current. Older out-of-order
callbacks cannot replace a newer revision. The first terminal result for each revision wins;
duplicate deliveries cannot reverse it. Upload requests themselves do not have idempotency
keys: deliberately submitting the same file twice creates two revisions.

## Authorization

| Action | Private asset | Workspace asset |
| --- | --- | --- |
| Read history, download originals/previews, inspect analysis | Owner with `assets:read` | Viewer, editor, admin, owner |
| Upload/select a revision | Owner with `assets:upload` | Editor, admin, owner |
| Move to trash | Owner with `assets:delete` | Editor, admin, owner |
| List trash, restore or permanently delete | Owner with `assets:delete` | Admin, owner |

Global identity administrators do not bypass private ownership or workspace membership.
Removing an uploader from a workspace immediately removes their access to every revision;
the remaining team retains access. Restoration never changes ownership or membership.
There are no independent per-version ACLs.

## Storage and consistency

- PostgreSQL `assets` retains the stable identity, current content projection,
  `current_version_id`, `deleted_at` and `purge_after`.
- `asset_versions` belongs to the asset aggregate. Each row has a UUID, asset FK, a unique
  per-asset revision number and a typed serialized content snapshot. Original storage keys,
  content descriptors and uploader provenance are immutable; processing completes the
  snapshot once. Reads use the current projection; aggregate mutations load the history.
- The asset row is locked when assigning revision numbers, accepting results, selecting
  content, restoring or purging. Concurrent uploads therefore receive distinct consecutive
  numbers. This intentionally favors simple consistency over high write throughput on a
  single asset. Loading and saving aggregate history is linear in revision count; this is
  not designed for millions of revisions on one asset.
- Original objects have unique service-generated S3 keys. Previews use
  `previews/{version_id}/thumbnail.webp`, so another revision cannot overwrite them.
- Processing messages retain schema version `1` and add an optional `version_id`. Missing
  values identify revision one using `asset_id`, preserving existing queued messages.
  Callbacks carry both the stable asset ID and the revision ID. The service validates that
  the revision belongs to the asset and that the preview key matches that revision.
- MongoDB analysis documents and their SQL outbox intents are keyed by revision UUID.
  Existing document IDs already equal revision-one IDs. Metadata for the current revision
  is resolved through PostgreSQL; a pending Mongo projection returns `null`.
- Revision registration and processing intent share one SQL transaction. S3 upload precedes
  that transaction, as with initial uploads; a process/database failure at this boundary can
  leave an unreferenced original. An orphan-object reconciliation job is not implemented.
- Elasticsearch indexes only the current filename/content type under the stable asset ID.
  Selection, callbacks, soft deletion and restoration enqueue projection refreshes.
  Authoritative SQL filters exclude deleted assets immediately, including while search
  updates are pending. Historical filenames are not independently searchable.

## Retention and cleanup

The recovery period is currently a fixed **30 days**, measured in UTC from the first
deletion. Repeated deletion cannot extend it. Recovery at or after the deadline is rejected.
Restoring and subsequently deleting an active asset starts a new recovery period.

Each asset-service replica runs a lightweight retention scheduler every 60 seconds.
`FOR UPDATE SKIP LOCKED` prevents replicas from purging the same aggregate concurrently.
The scheduler selects at most 20 due assets per pass. It atomically deletes canonical
metadata and writes one binary-cleanup intent per revision, plus search and Mongo cleanup
intents. Actual S3 deletion belongs to worker-service, which accesses no asset database.

Cleanup operations are idempotent. Transient S3/HTTP transport failures are retried through
RabbitMQ without the finite processing retry cutoff. Cleanup may finish after the asset
has disappeared from the trash. A processing task already in flight cannot resurrect a
purged asset: its callback receives 404 and the worker removes the late preview. Normal
processing errors continue to follow the existing bounded retry/dead-letter policy.

There is no recycle bin for individual revisions, legal hold, quota, configurable retention,
or operator-facing cleanup-progress screen yet. Trash is recovery convenience, not backup.

## HTTP API

All public paths below are exposed under `/api` by the gateway and require authentication.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/assets/{id}/versions?limit=50&offset=0` | Revision history, newest first |
| POST | `/assets/{id}/versions?filename=...` | Raw body upload with a supported `Content-Type` |
| POST | `/assets/{id}/versions/{version_id}/select` | Select ready content |
| GET | `/assets/{id}/content?version_id=...` | Download a particular original |
| GET | `/assets/{id}/content?version_id=...&preview=true` | Download its preview |
| GET | `/assets/{id}/metadata?version_id=...` | Read its technical analysis |
| DELETE | `/assets/{id}` | Move the whole asset to trash |
| GET | `/assets/trash?limit=50&offset=0` | Personal trash |
| GET | `/assets/trash?collection_id=...&limit=50&offset=0` | Authorized collection trash |
| POST | `/assets/{id}/restore` | Restore all revisions |
| DELETE | `/assets/{id}/purge` | Permanently delete an already-trashed asset |

Omitting `version_id` reads current content. History/trash limits are 1–100. A guessed
revision ID never bypasses the authorization check on its owning asset.

## Migration and deployment

Alembic revision `0006_versions` converts existing assets into revision one without moving
S3 objects, changing public IDs, or rewriting existing Mongo documents. The first revision
UUID equals the existing asset UUID. Subsequent revisions have fresh UUIDs.

Upgrade workers **before** enabling the new asset-service endpoints. Old workers ignore
the revision field and use asset-level preview keys, so they must not consume new revision
uploads. The new worker remains compatible with old messages and the existing API for
revision-one work. Then apply the asset-service migration and deploy the new API/frontend.

The migration refuses downgrade because dropping history could strand retained objects and
change what users can recover. Do not roll an old application image back onto this schema
after versioned uploads; use a forward fix or a coordinated database/object-store restore.

Domain regression tests cover retention deadlines, preservation of older content, selection,
duplicate callbacks and out-of-order completion. Existing service/unit and database tests
remain part of local verification. Comprehensive acceptance scenarios and CI/CD are reserved
for the next project stage.
