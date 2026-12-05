# Processing worker

This guide applies to `worker-service/`. The Python process consumes RabbitMQ messages via aio-pika, processes original bytes in S3, stores previews and reports results through asset-service's private HTTP API. Keep database ownership with asset-service.

## Where to make changes

- `src/main.py` starts the worker with `python -m src.main`. `src/presentation/rabbitmq/consumer.py` owns topology, acknowledgement, delayed retries and trace continuation.
- `src/application/dto.py` defines the wire message. `src/application/process_asset_interactor.py` coordinates `process` and `delete` using ports in `src/application/ports.py`.
- `src/infrastructure/` contains the Pillow preview generator, technical analysis, S3 adapter and authenticated callback client. Keep application imports independent of adapters. `src/setup/config.py` reads worker settings and `src/setup/ioc/providers.py` wires implementations.

## Contracts to preserve

- Keep the async consumer responsive by running synchronous S3, Pillow and HTTP work off the event loop. Preserve per-message trace context across the processing thread, delayed retries and the callback. Keep file contents, credentials and sensitive metadata out of telemetry.
- Delivery is at least once. Acknowledge only after work succeeds, a terminal failure result is accepted or a retry/dead-letter copy is confirmed. `asset.events` routes to `asset.process`. `asset.retry` routes to the delayed `asset.process.retry` queue or `asset.process.dead`. Keep transient processing retries bounded and transient delete retries durable beyond that limit.
- Maintain compatibility with queued v1 messages. Missing `operation` means `process`, and missing `version_id` falls back to `asset_id` for deterministic `previews/<revision-id>/thumbnail.webp` keys. A delete removes the original and that revision's preview. When a ready callback returns `404`, remove the generated preview to handle a race with purge.
- Keep callback status, revision identity and typed analysis aligned with the asset-service internal controller and its outbox publisher. Use `X-Worker-Token` for the callback. Deploy compatible workers before enabling new producer behavior. Image analysis describes the stored original and preview generation applies EXIF orientation. Technical analysis contains counts and properties rather than file contents.

## Delivery and processing review

- In delivery changes, reason separately about validation failure,
  dependency failure, callback failure, and failure to confirm a retry
  publish. Check the exact order of publish, confirmation, and acknowledgement
  and preserve a retriable original delivery if publication fails.
- Test duplicate delivery and partial cleanup when touching storage or
  callback ordering. Keep object keys deterministic per revision. Preserve
  the callback and storage behavior when purge wins a race with processing.
  Keep processing retry budgets and durable delete retry behavior distinct.
- Validate message compatibility at both producer and consumer. Use typed DTOs
  for wire payloads and preserve legacy fallback semantics. Keep callback
  timeouts, authentication, and status classification explicit.
- For preview and analysis changes, cover EXIF orientation, supported content
  types, malformed content, and the distinction between the original's
  properties and the preview output. Keep blocking work off the event loop
  and preserve trace context when crossing a processing thread or retry.

## Service validation

Follow the [repository checks](../AGENTS.md#required-checks) with
`-Service worker-service`. Use `tests/unit/test_delivery.py` and
`tests/unit/test_cleanup.py` for broker and cleanup behavior. Use
`tests/unit/test_image_preview.py` and `tests/unit/test_analysis.py` for
changes to content handling. Assert externally visible calls and ordering in
delivery tests, including failures before acknowledgement.

For changes to message routing, callback contracts, or stored previews,
start the Compose stack and exercise the actual upload-to-preview workflow
from the repository root.

```powershell
uv run --project auth-service python utilites/smoke.py
```

See the [worker README](README.md) and
[revision rollout order](../docs/versions.md).
