# Processing worker

A Python RabbitMQ consumer using **aio-pika directly**, without Celery. It reads originals from S3, creates previews and technical analysis, then reports results through asset-service's private API. It has no database access.

## Run

Start the [root Compose deployment](../README.md). The worker entry point is `python -m src.main`. Compose currently runs four replicas; each uses prefetch 1. The async consumer offloads synchronous image/S3/callback work to a thread so it does not block the RabbitMQ event loop.

## Workflow

1. Receive a versioned process/delete message from `asset.process`.
2. For processing, download the original and generate a deterministic WebP preview.
3. Extract SHA-256, original byte size and MIME type; add image dimensions/format/mode or UTF-8 text character/line counts.
4. POST the result and analysis to asset-service using the worker credential.
5. Acknowledge only after processing or confirmed publication of a retry copy.

Images use aspect-preserving thumbnails and EXIF orientation correction. PDF and plain text receive a format icon; PDF page rendering, OCR and document text extraction are not implemented. Image analysis reports original stored dimensions before orientation correction. Invalid UTF-8 text is counted with replacement characters. No original content or EXIF location data is included in analysis.

## Delivery and deletion

`asset.events` routes durable work to `asset.process`. Transient storage/HTTP failures receive up to three delayed retries through `asset.retry` and `asset.process.retry`, with a two-second TTL. Malformed messages and exhausted retry publication paths are parked in `asset.process.dead`; processing exhaustion can instead record a failed asset after a successful callback. Inspect failure paths in `src/presentation/rabbitmq/consumer.py` before adding a replay operation.

Delivery is at least once. Deterministic preview keys and idempotent callbacks make duplicate delivery safe for the current immutable-original workflow. Delete messages remove the original and preview. If deletion races with processing, a missing-asset callback causes the worker to remove its newly generated preview. Transient cleanup failures continue retrying through the retry queue without the normal processing retry cutoff. Inspect retry queue depth and worker logs when cleanup cannot reach S3.

## Boundaries

- `src/application`: message contract, ports and processing workflow.
- `src/infrastructure`: S3, HTTP callback, image/analysis adapters and OTel SDK.
- `src/presentation/rabbitmq`: topology, acknowledgements, retries and trace propagation.
- `src/setup`: configuration, dependency wiring and logging.

The small analysis DTO is a versioned service contract, not an import from asset-service's domain. Changes to that contract must remain compatible with pending messages and rolling worker/API versions.

## Configuration and observability

Compose provides `WORKER_BROKER_URL`, `WORKER_S3_ENDPOINT`, `WORKER_S3_ACCESS_KEY`, `WORKER_S3_SECRET_KEY`, `WORKER_S3_BUCKET`, `WORKER_ASSET_SERVICE_URL` and `WORKER_TOKEN`.

Loguru emits JSON by default; `LOG_FORMAT=text` selects readable logs. OTel continues W3C trace context from RabbitMQ headers, including retries, and propagates it on the result callback. `assetflow.worker.deliveries` counts handled deliveries, **not successful asset completions**. Open a log's trace ID in Jaeger to correlate processing with the upload. Grafana plots the aggregate delivery rate from Prometheus while preserving individual replica counters. [Monitoring and Jaeger walkthrough](../docs/observability.md).

## Checks

From this directory:

```powershell
uv sync --frozen
uv run ty check src tests
uv run mypy src tests
uv run ruff check src tests
uv run ruff format --check src tests
uv run pytest -q
```

Tests cover processing, preview behavior, deletion races and metadata extraction. The root deployment smoke script exercises the real RabbitMQ/S3/callback chain. There is no claim of exactly-once delivery, malware detection or production-scale throughput testing.

## Revision-aware processing

Messages optionally carry `version_id`; missing values fall back to `asset_id` for existing tasks. Each revision gets its own preview key and callback identity. Purging a history schedules one cleanup message per revision. Deploy this worker before upgrading the asset API to accept revision uploads. See [version lifecycle and rollout order](../docs/versions.md).
