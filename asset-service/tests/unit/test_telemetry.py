"""Trace boundaries preserve correlation without exporting authentication data."""

import allure
import pytest
from litestar import Litestar, get
from litestar.testing import TestClient
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from src.infrastructure.telemetry import carrier, start_telemetry
from src.presentation.telemetry import TelemetryMiddleware

pytestmark = [
    allure.epic("Observability"),
    allure.feature("Trace Propagation"),
]


def test_http_trace_excludes_credentials_and_query_strings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test")

    def get_test_tracer(_name: str) -> trace.Tracer:
        return tracer

    monkeypatch.setattr(trace, "get_tracer", get_test_tracer)

    @get("/probe", sync_to_thread=False)
    def probe() -> dict[str, bool]:
        return {"ok": True}

    app = Litestar(route_handlers=[probe], middleware=[TelemetryMiddleware])

    with TestClient(app) as client:
        response = client.get(
            "/probe?code=private-oauth-code",
            headers={
                "Authorization": "Bearer private-token",
                "Cookie": "session=private",
            },
        )

    spans = exporter.get_finished_spans()
    assert response.status_code == 200
    assert len(spans) == 1
    assert dict(spans[0].attributes or {}) == {
        "http.request.method": "GET",
        "http.response.status_code": 200,
    }
    provider.shutdown()


def test_trace_carrier_round_trips_parent_context() -> None:
    provider = TracerProvider()
    tracer = provider.get_tracer("test")

    with tracer.start_as_current_span("parent") as parent:
        headers = carrier()

    assert set(headers) == {"traceparent"}
    assert format(parent.get_span_context().trace_id, "032x") in headers["traceparent"]
    provider.shutdown()


def test_telemetry_stays_disabled_without_export_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)

    telemetry = start_telemetry("test")

    assert telemetry is None
