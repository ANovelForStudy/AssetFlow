# Proposed document storage boundary (not implemented)

The useful addition is a metadata enrichment capability: EXIF and dimensions for images, page structure and extracted text for PDF, codecs and duration for video, and versioned OCR results. These results have different nested schemas and evolve independently of ownership, identity and asset lifecycle.

Keep ownership, permissions, asset lifecycle and transactional outboxes in the existing PostgreSQL services; retain originals and large OCR outputs in S3. A future `metadata-service` would own its document database and expose validated metadata through its API. Other services must not access its collections directly.

Suggested document fields: `asset_id`, `asset_version`, `schema_version`, `processor_version`, `media_type`, `extracted_at`, and typed `image`, `document` or `video` sections. Enforce validation and size limits even with a flexible schema. Index asset ID and version; use a unique event ID for idempotent processing.

The asset outbox publishes versioned lifecycle events to RabbitMQ. The metadata consumer enriches a file, persists its result and a durable publication intent, then acknowledges delivery. A publisher delivers the result event to update the Elasticsearch projection. Retries are idempotent; deletion events create tombstones so late processing results cannot resurrect removed metadata. Do not rely on direct database-plus-broker dual writes. Binary outputs remain references to S3 objects.

Elasticsearch remains a rebuildable search projection, not the source of extracted metadata. Search results must still pass the asset service's ownership and existence checks. This enables later searches such as “PDF invoices with a VAT number” or filters by image dimensions without mixing search authorization with document processing.

## Storage options

- MongoDB Community uses SSPL, which is not OSI-approved. It is source-available; it should not be described as permissively licensed open source. See the [official licensing FAQ](https://www.mongodb.com/legal/licensing/server-side-public-license/faq).
- FerretDB is Apache-2.0 and translates MongoDB wire protocol operations to PostgreSQL with the DocumentDB extension. It is a candidate for practicing MongoDB-style clients under a permissive license, not a promise of complete MongoDB compatibility or equivalent adoption. Validate the exact indexing, transaction and query features against its compatibility documentation before choosing it. See the [official repository](https://github.com/FerretDB/FerretDB).
- Keeping enrichment documents in PostgreSQL JSONB is the least operationally expensive option for the current workload. A separate database is justified when the enrichment boundary and query needs become substantial, or when practicing a document database is an explicit project goal.

Recommendation: first add one useful enrichment flow (image EXIF or PDF text), then choose MongoDB or FerretDB according to the license requirement. No document database is introduced by the current changes.
