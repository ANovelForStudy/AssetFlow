"""Explicit OTLP SDK lifecycle and safe W3C propagation."""

import os
from dataclasses import dataclass
from uuid import uuid4

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator


def carrier() -> dict[str, str]:
    """Export only trace context, without baggage or application credentials."""
    headers: dict[str, str] = {}
    TraceContextTextMapPropagator().inject(headers)
    return headers


@dataclass(frozen=True, slots=True)
class Telemetry:
    """Own process-level providers and flush them during graceful shutdown."""

    traces: TracerProvider
    meters: MeterProvider

    def close(self) -> None:
        self.meters.shutdown()
        self.traces.shutdown()


def start_telemetry(service: str) -> Telemetry | None:
    """Enable OTLP export only when an endpoint is explicitly configured."""
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    if (
        endpoint is None
        or not endpoint
        or os.getenv("OTEL_SDK_DISABLED", "false").lower() == "true"
    ):
        return None
    resource = Resource.create({
        "service.name": service,
        "service.version": "0.1.0",
        "service.instance.id": str(uuid4()),
    })
    traces = TracerProvider(resource=resource)
    traces.add_span_processor(
        BatchSpanProcessor(
            OTLPSpanExporter(endpoint=f"{endpoint.rstrip('/')}/v1/traces", timeout=5)
        )
    )
    meters = MeterProvider(
        resource=resource,
        metric_readers=[
            PeriodicExportingMetricReader(
                OTLPMetricExporter(
                    endpoint=f"{endpoint.rstrip('/')}/v1/metrics", timeout=5
                ),
                export_interval_millis=15_000,
            )
        ],
    )
    trace.set_tracer_provider(traces)
    metrics.set_meter_provider(meters)
    return Telemetry(traces, meters)
