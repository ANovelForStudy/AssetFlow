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

## Checks

Run from this directory with Python 3.13 and uv.

```powershell
uv sync --locked
uv run pytest tests/unit -q
uv run lint-imports
pwsh -NoProfile -File ../utilites/check.ps1 -Service worker-service
```

For delivery changes, start with `tests/unit/test_delivery.py` and `tests/unit/test_cleanup.py`. For image or analysis changes, use `test_image_preview.py` and `test_analysis.py` in the same directory. Validate producer or callback changes through the live Compose pipeline with `utilites/smoke.py` from the repository root. See the [worker README](README.md) and [revision rollout order](../docs/versions.md).
