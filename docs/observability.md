# Observability: Grafana, Prometheus and Jaeger

## Start and access

From the repository root:

```powershell
uv run --project auth-service python utilites/bootstrap.py
docker compose -f infrastructure/compose/compose.yaml up -d --build
```

| Interface | URL | Credentials |
| --- | --- | --- |
| Grafana | http://localhost:3000 | `admin` / `GRAFANA_ADMIN_PASSWORD` in the ignored Compose `.env` |
| Prometheus | http://localhost:9090 | No authentication; loopback only |
| Jaeger | http://localhost:16686 | No authentication; loopback only |

Grafana provisions the **Prometheus** data source and the **AssetFlow / AssetFlow overview** dashboard automatically. Its URL is http://localhost:3000/d/assetflow-overview. The dashboard JSON and provisioning files are version-controlled; edit them in the repository, not the provisioned dashboard in the UI. Save a copy under another name for experiments. Grafana's initial admin password is applied on first database initialization; changing the environment does not rotate an existing user's password.

All UI ports bind to 127.0.0.1. OTLP and scrape ports are private to the Docker network. These are local administration interfaces, separate from application RBAC. Kibana still explores the asset search index; it is not the tracing backend.

## Signal flow

```mermaid
flowchart LR
    APIs[Auth + Asset HTTP spans and metrics] -->|OTLP HTTP| Collector
    Worker[Worker delivery spans and metrics] -->|OTLP HTTP| Collector
    Collector -->|OTLP gRPC| Jaeger
    Prometheus -->|scrape :8889| Collector
    Prometheus -->|scrape self metrics :8888| Collector
    Prometheus -->|scrape :8888| Jaeger
    Grafana --> Prometheus
    Grafana -->|Browser trace links| Jaeger
    Jaeger --> Badger[(Local trace volume)]
    Prometheus --> TSDB[(Local metrics volume)]
```

Each application process initializes the Python SDK explicitly and gets a unique `service.instance.id`. This keeps cumulative counters from different replicas distinct before PromQL aggregates them. `service.name` remains stable. Domain/application code does not import telemetry.

## What the dashboard measures

- Scrape target reachability (`up`): the Collector application endpoint, Collector self-metrics, Jaeger self-metrics and Prometheus. A green target is **not** proof that every application or database is healthy.
- HTTP requests/second by service, p95 and mean server latency, and the fraction of HTTP 5xx responses.
- Worker handled deliveries/second, including process/delete messages and handled failures. This is **not** a successful-asset counter.

Prometheus names are `http_server_request_duration_seconds_{bucket,sum,count}` and `assetflow_worker_deliveries_total`. Labels include `service_name`, `service_instance_id`, HTTP method and HTTP status where applicable. Dashboard queries select `otel_scope_name="assetflow.http"` to exclude duplicate FastAPI framework measurements and health probes. They aggregate replicas after applying `rate()` so counter resets are handled separately.

HTTP metrics export every 15 seconds, Collector batches for up to 5 seconds and Prometheus scrapes every 15 seconds. Allow roughly 30–60 seconds after traffic; rate graphs need at least two samples. Idle latency/error-ratio panels can be empty instead of showing a misleading zero. The default dashboard range is 30 minutes, with five-minute rate windows.

The Prometheus data source maps supported histogram exemplars' `trace_id` labels to Jaeger. Exemplars are sampled and optional; not every graph point has one. These open the Jaeger UI in the browser. Grafana 13.3.1's bundled Jaeger data source failed its health check against Jaeger 2.23.0 because it requested removed legacy API endpoints. It is therefore not provisioned; use the direct links and Jaeger Search instead of Grafana Explore for traces.

## Working with Jaeger

### Find an upload trace

1. Open the application at http://localhost:8080 and upload a small image or text file. Wait for READY. Alternatively run the deployment smoke command below.
2. Open http://localhost:16686. In **Search**, choose service **worker-service**, **Span Name → asset.process**, and a recent time range such as **Last Hour**. Click **Find Traces**.
3. Open a result. A complete upload trace includes **asset-service**, **auth-service** and **worker-service**. Delete deliveries also use `asset.process`; unlike upload processing, they have no successful processing-result callback span.
4. Expand the span tree and inspect the timeline. The root asset HTTP POST receives the upload; an auth HTTP GET checks the principal; the worker's consumer span handles the RabbitMQ delivery; its child asset HTTP POST records the result.

```text
asset-service: HTTP POST (upload)
├─ auth-service: HTTP GET (principal validation)
└─ worker-service: asset.process (asynchronous delivery)
   └─ asset-service: HTTP POST (processing result)
```

The upload request can finish before the worker starts. That is expected: the trace crosses a durable asynchronous boundary. The gap includes outbox polling, broker delivery and worker scheduling; it is not a dedicated measurement of RabbitMQ queue latency. A child span extending past its parent does not by itself mean clock skew or a failed request.

### Interpret a slow or failed operation

- A long root HTTP POST suggests time spent in the upload request, including authorization and storage work.
- A long auth child points toward principal validation; it does not identify the exact SQL/Valkey operation because dependency spans are not implemented yet.
- A long `asset.process` span includes original download, preview/analysis work, callback and acknowledgement/retry handling.
- A long callback child points toward result persistence in asset-service.
- For HTTP failures, inspect `http.status_code` (the SDK emits `http.response.status_code`; the storage adapter normalizes it); server 5xx spans have error status. Handled business processing failures are not currently marked as errors on worker spans. Check the asset's FAILED state and structured worker logs too.
- Multiple worker delivery spans under one producer can reflect at-least-once redelivery/retries, not necessarily multiple user uploads.

Custom HTTP spans use method-only names. FastAPI also emits framework spans with route/path and endpoint metadata. Custom instrumentation does not record request bodies, query strings, credentials, filenames or file contents. This means Jaeger is not searchable by filename or asset ID. Use the worker log's `asset_id` to find its `trace_id`, then paste that ID into Jaeger's trace lookup or open `http://localhost:16686/trace/<trace_id>`.

### Verify the complete pipeline

```powershell
uv run --project auth-service python utilites/smoke.py
uv run --project auth-service python utilites/observability.py
```

The first command creates disposable test traffic (test accounts remain; the test asset is deleted). The second waits for export/scraping, checks all four Prometheus targets, application metrics, the Grafana Prometheus source and the dashboard's PromQL, and finds a trace with a worker → asset callback parent relationship across three services. It prints a direct trace URL. Run against the local deployment only. It reads the local Grafana password without printing it.

In Grafana, **Explore → Prometheus** provides ad hoc PromQL, for example:

```promql
sum by (service_name) (rate(http_server_request_duration_seconds_count{otel_scope_name="assetflow.http"}[5m]))
histogram_quantile(0.95, sum by (le, service_name) (rate(http_server_request_duration_seconds_bucket{otel_scope_name="assetflow.http"}[5m])))
sum(rate(assetflow_worker_deliveries_total[5m]))
```

## Storage and failure boundaries

Jaeger v2 runs as a single process with embedded Badger. The `jaeger_data` volume preserves traces through restarts, with a configured 72-hour span TTL. Badger is a local single-node choice, not an HA/distributed deployment. Traces do not share the application's Elasticsearch data.

Prometheus uses `prometheus_data`, with 15-day retention and a 2 GB retention-size limit (whichever applies first; WAL/head data and housekeeping still require extra disk space). Grafana persists its database in `grafana_data`. Do not use `down -v` for routine restarts.

The Collector queues and retries trace export to Jaeger for up to five minutes using bounded in-memory queues. It is not a durable telemetry outbox: telemetry can be lost on Collector restart, prolonged outage or buffer exhaustion. Prometheus can scrape only while its targets are reachable. Old exported metric series expire from the Collector after five minutes without updates. Business requests do not wait for the monitoring backends.

`OTEL_EXPORTER_OTLP_ENDPOINT` enables application export; `OTEL_SDK_DISABLED=true` disables it. SDK providers flush on graceful shutdown. Sampling uses the SDK's default parent-based policy. Resource IDs change on process restart; PromQL must preserve per-instance counters until after `rate()`.

## Troubleshooting

```powershell
docker compose -f infrastructure/compose/compose.yaml ps
docker compose -f infrastructure/compose/compose.yaml logs --tail 100 otel-collector jaeger prometheus grafana
docker compose -f infrastructure/compose/compose.yaml logs --tail 100 worker-service
```

For missing traces, generate fresh traffic, broaden the Jaeger time window and check the worker service selector. Confirm exporter connectivity in Collector logs. For missing graphs, inspect Prometheus **Status → Target health**, then query the metric directly. A stale historical trace cannot be recovered if it was never exported or has expired.

No log backend, Alertmanager notifications, infrastructure database/broker exporters, frontend spans, S3/SQL client spans, queue-lag measurement or processing-success metrics are installed yet. Jaeger's service-performance/dependency views are not configured with a span-metrics or dependency-aggregation pipeline; use Search and the provisioned Grafana dashboard. Logging remains structured stdout with trace/span correlation, ready for a later Vector/Loki pipeline.

References: [Jaeger v2 configuration](https://www.jaegertracing.io/docs/2.23/deployment/configuration/), [Badger storage](https://www.jaegertracing.io/docs/2.23/storage/badger/), [Grafana provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/), [Prometheus configuration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/).
