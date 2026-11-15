# Technical analysis document store

## Implemented boundary

MongoDB Community 8.0 stores technical analysis owned by **asset-service**. The project retains three application services: a separate metadata microservice is unnecessary for this small workflow. Worker extracts a typed result and calls asset-service; it receives no MongoDB or SQL credentials.

PostgreSQL remains authoritative for ownership, permissions, lifecycle and projection intent. SeaweedFS stores binary content. Elasticsearch remains a rebuildable filename search projection. MongoDB has one collection, `assetflow.analyses`, keyed uniquely by the asset UUID string in `_id`.

```json
{
  "_id": "asset-uuid",
  "analysis": {
    "schema_version": 1,
    "processor_version": "1",
    "sha256": "64 hexadecimal characters",
    "size_bytes": 1024,
    "media_type": "image/png",
    "image": {"width": 320, "height": 200, "format": "PNG", "mode": "RGB"},
    "text": null
  }
}
```

Text analysis contains character and line counts; PDF currently has only generic fields. There is no OCR, PDF text extraction, video analysis, GPS/EXIF collection or full-text indexing. Documents contain technical summaries, not original file contents. Original assets are immutable in this version; schema and processor versions prepare for contract evolution, not an implemented revision history.

## Transaction and projection

The result callback locks the canonical asset, validates the result against its size/type and commits the terminal state together with serialized analysis in `metadata_outbox`. The intent is keyed by asset ID. A relay locks pending rows with `FOR UPDATE SKIP LOCKED`, replaces the MongoDB document with `upsert=True`, then deletes the SQL intent in that transaction.

If MongoDB fails, the SQL transaction rolls back and retains intent. If MongoDB succeeds but the SQL transaction fails, replay repeats an idempotent replacement. MongoDB outages delay visibility without losing accepted results. Pending and pre-feature assets return null; unavailable MongoDB returns 503. No distributed transaction is implied.

## Deletion ordering

Deletion locks the same asset and removes it while staging a null-body metadata intent, search intent and binary cleanup event. The relay interprets null as an idempotent document deletion. A concurrent projection holds the outbox row lock; the deletion update waits and is processed afterward. A late callback cannot reinsert an intent for a missing asset because the canonical row no longer exists.

The API checks SQL existence and permissions **before** querying MongoDB. A stale document during asynchronous cleanup is inaccessible through the application. Administrators inspecting MongoDB directly can see it until cleanup completes. Physical deletion across stores is eventual.

This ordering relies on immutable originals and the asset/outbox locking protocol. Future reprocessing or revisions need version-aware updates before accepting out-of-order results. MongoDB is not automatically backfilled if its volume is lost after intents were consumed; a rebuild/reanalysis utility and backups remain future work.

## Operational choice

The [official MongoDB image](https://hub.docker.com/_/mongo) is available. Community Server uses [SSPL](https://www.mongodb.com/legal/licensing/server-side-public-license/faq), which is source-available and not OSI-approved. This application embeds MongoDB as an internal dependency; it does not offer MongoDB itself as a service. Different distribution/hosting models require their own licensing assessment.

FerretDB was authorized as a fallback but is not deployed. PostgreSQL JSONB would be simpler operationally at this workload; MongoDB is intentional practice with a document-store boundary and evolving typed enrichment. A document database does not remove schema validation or consistency obligations.

MongoDB is private on the Compose network. Only its application credential is given to asset-service; the separate root identity is for administration. See [administration commands](../README.md#inspect-mongodb) and [asset-service documentation](../asset-service/README.md).
