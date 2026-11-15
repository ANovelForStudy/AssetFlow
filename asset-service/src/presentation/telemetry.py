"""HTTP spans with bounded labels and no URLs, bodies, cookies or query strings."""

from http import HTTPStatus
from time import perf_counter

from litestar.enums import ScopeType
from litestar.types import ASGIApp, Message, Receive, Scope, Send
from opentelemetry import metrics, trace
from opentelemetry.trace import SpanKind, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator


class TelemetryMiddleware:
    """Observe requests without collecting authentication or file payloads."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != ScopeType.HTTP or scope["path"] == "/health":
            await self.app(scope, receive, send)
            return
        headers = {
            key.decode("latin1"): value.decode("latin1")
            for key, value in scope["headers"]
            if key in {b"traceparent", b"tracestate"}
        }
        method: str = scope["method"]
        if method not in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}:
            method = "_OTHER"
        status = HTTPStatus.INTERNAL_SERVER_ERROR.value
        started = perf_counter()

        async def observe(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        with trace.get_tracer("assetflow.http").start_as_current_span(
            f"HTTP {method}",
            context=TraceContextTextMapPropagator().extract(headers),
            kind=SpanKind.SERVER,
            record_exception=False,
            set_status_on_exception=False,
        ) as span:
            try:
                await self.app(scope, receive, observe)
            finally:
                attributes: dict[str, str | int] = {
                    "http.request.method": method,
                    "http.response.status_code": status,
                }
                span.set_attributes(attributes)
                if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
                    span.set_status(StatusCode.ERROR)
                metrics.get_meter("assetflow.http").create_histogram(
                    "http.server.request.duration", unit="s"
                ).record(perf_counter() - started, attributes)
