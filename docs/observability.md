# OpenTelemetry foundation

AssetFlow explicitly initializes the Python OTel SDK in each application process. No auto-instrumentation agent is required. Domain/application code remains independent of telemetry; transport and infrastructure adapters own instrumentation.

## Available signals

| Signal | Current coverage |
| --- | --- |
| Traces | Auth and asset HTTP server requests; worker RabbitMQ delivery spans |
| Metrics | `http.server.request.duration` in seconds by HTTP method/status; `assetflow.worker.deliveries` |
| Logs | Existing Loguru JSON with `service`, `trace_id`, `span_id` in extra fields |

HTTP health probes are excluded. Span names are bounded (`HTTP GET`, `HTTP POST`, `asset.process`); metric labels contain no filenames, user IDs or asset IDs. URL paths, query strings, headers, bodies and exception messages are not collected as span attributes. Trace propagation allows only W3C traceparent/tracestate, not baggage. Log correlation is present only while a span is active; background logs may have null IDs.

## Cross-service trace path

The asset HTTP span writes trace context into the durable processing outbox payload. The relay restores it into RabbitMQ headers. The worker creates a consumer span with that parent; retry messages retain headers. Context survives `asyncio.to_thread`, and the HTTP callback carries the worker context back to asset-service. The asset authentication lookup also propagates context to auth-service.

This first increment does not create separate database, S3, Elasticsearch or MongoDB client spans, a producer relay span, or frontend browser spans. It also does not provide business success/failure metrics, queue depth metrics or end-to-end SLOs yet. Worker delivery counts include handled failed/retried messages.

## Export and lifecycle

Compose sets `OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318`. Each process exports traces in batches to `/v1/traces` and metrics every 15 seconds to `/v1/metrics`. Export calls use a five-second timeout. Providers flush/shut down on graceful application exit. Without that environment variable the SDK is not started. Set `OTEL_SDK_DISABLED=true` to disable it explicitly.

`infrastructure/otel/collector.yaml` configures OTLP HTTP, a memory limiter, batching and the **debug exporter at basic verbosity**. Its port is private to the Docker network. The debug exporter reports received batch counts, not persistent trace storage. Export failure does not make uploads depend on the collector; bounded SDK buffers can drop telemetry during outages. Traces are sampled by the SDK's default parent-based sampler; sampling policy should be designed before deploying under load.

```powershell
docker compose -f infrastructure/compose/compose.yaml logs --tail 50 otel-collector
docker compose -f infrastructure/compose/compose.yaml logs --tail 50 worker-service
uv run --project auth-service python utilites/smoke.py
```

After traffic, expect trace batches and, within the export interval, metric batches in Collector logs. The smoke script validates business behavior, not trace storage. Current telemetry has no UI. Kibana is connected to the asset search Elasticsearch cluster, not to an APM/OTel backend.

## Next increments

1. Add Jaeger with OTLP ingestion and a Collector OTLP exporter; inspect upload → worker → callback trace continuity.
2. Add a Collector Prometheus exporter or a remote-write pipeline, plus Prometheus scraping and retention.
3. Add Grafana data sources and dashboards for request latency/errors, processing duration, retries and outbox lag.
4. Add explicit dependency spans and business outcomes, then queue/DB/Elasticsearch exporters and alerts.
5. Ship structured logs through Vector/Loki with trace links; retain the current redaction discipline.

No Prometheus, Jaeger, Grafana, Loki, APM server or Kubernetes resources are installed in this increment. Production telemetry additionally needs transport security, retention/access policy, sampling, resource limits and a review of every new attribute for sensitive data and cardinality.
