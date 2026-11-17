"""Verify the deployed monitoring pipeline after running smoke.py or uploading a file."""

import json
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx


def complete_trace(response: httpx.Response) -> str | None:
    """Find a three-service upload with a worker callback in OTLP JSON chunks."""
    traces: dict[str, list[tuple[str, str, str]]] = {}
    for chunk in response.text.splitlines():
        for resource in json.loads(chunk)["result"]["resourceSpans"]:
            service = next(
                attribute["value"]["stringValue"]
                for attribute in resource["resource"]["attributes"]
                if attribute["key"] == "service.name"
            )
            for scope in resource["scopeSpans"]:
                for span in scope["spans"]:
                    traces.setdefault(span["traceId"], []).append((
                        service,
                        span["spanId"],
                        span.get("parentSpanId", ""),
                    ))
    for trace_id, spans in traces.items():
        services = {service for service, _, _ in spans}
        workers = {
            span_id for service, span_id, _ in spans if service == "worker-service"
        }
        if {"auth-service", "asset-service", "worker-service"} <= services and any(
            service == "asset-service" and parent in workers
            for service, _, parent in spans
        ):
            return trace_id
    return None


def verify() -> str:
    """Check real metrics, a cross-service trace and provisioned Grafana resources.

    Returns:
        A URL for inspecting the verified trace in Jaeger.
    """
    root = Path(__file__).resolve().parents[1]
    settings = dict(
        line.split("=", 1)
        for line in (root / "infrastructure/compose/.env").read_text().splitlines()
        if "=" in line and not line.startswith("#")
    )
    with httpx.Client(timeout=10) as client:
        targets = client.get("http://localhost:9090/api/v1/targets")
        targets.raise_for_status()
        active = targets.json()["data"]["activeTargets"]
        assert len(active) == 4
        assert all(item["health"] == "up" for item in active)
        for metric in (
            "http_server_request_duration_seconds_count",
            "assetflow_worker_deliveries_total",
        ):
            response = client.get(
                "http://localhost:9090/api/v1/query", params={"query": metric}
            )
            response.raise_for_status()
            assert response.json()["data"]["result"], f"No samples for {metric}"
        now = datetime.now(UTC)
        traces = client.get(
            "http://localhost:16686/api/v3/traces",
            params={
                "query.service_name": "worker-service",
                "query.search_depth": 20,
                "query.start_time_min": (now - timedelta(hours=1)).isoformat(),
                "query.start_time_max": now.isoformat(),
            },
        )
        traces.raise_for_status()
        trace_id = complete_trace(traces)
        assert trace_id is not None, "No complete upload/worker/callback trace yet"
        auth = ("admin", settings["GRAFANA_ADMIN_PASSWORD"])
        dashboard = client.get(
            "http://localhost:3000/api/dashboards/uid/assetflow-overview", auth=auth
        )
        dashboard.raise_for_status()
        health = client.get(
            "http://localhost:3000/api/datasources/uid/prometheus/health", auth=auth
        )
        health.raise_for_status()
        assert health.json()["status"] == "OK"
        for panel in dashboard.json()["dashboard"]["panels"]:
            for target in panel["targets"]:
                query = client.get(
                    "http://localhost:9090/api/v1/query",
                    params={"query": target["expr"]},
                )
                query.raise_for_status()
                assert query.json()["status"] == "success"
        return f"http://localhost:16686/trace/{trace_id}"


def main() -> None:
    """Allow for SDK export, Collector batches and Prometheus scrape intervals."""
    deadline = time.monotonic() + 90
    while True:
        try:
            trace_url = verify()
            break
        except (AssertionError, httpx.HTTPError, KeyError, json.JSONDecodeError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(5)
    print(
        "PASS: Prometheus samples/targets, three-service trace, Grafana source/dashboard"
    )
    print(f"Verified trace: {trace_url}")


if __name__ == "__main__":
    main()
