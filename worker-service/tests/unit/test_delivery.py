"""Delivery acknowledgement must follow confirmed processing or durable parking."""

from typing import TYPE_CHECKING, cast
from unittest.mock import AsyncMock, Mock

import allure
import pytest
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from src.application.dto import ProcessAssetMessage
from src.infrastructure.telemetry import carrier
from src.presentation.rabbitmq.consumer import handle_message, publish_for_retry

if TYPE_CHECKING:
    from aio_pika.abc import AbstractExchange, AbstractIncomingMessage

    from src.application.process_asset_interactor import ProcessAssetInteractor
    from src.infrastructure.asset_service_client import AssetServiceClient

pytestmark = [
    allure.epic("Asset Processing"),
    allure.feature("Message Delivery and Retry"),
]


@pytest.mark.asyncio
async def test_successful_processing_acknowledges_delivery() -> None:
    message = Mock(
        headers={},
        body=b'{"version":1,"asset_id":"asset","object_key":"key","content_type":"text/plain"}',
    )
    message.ack = AsyncMock()
    exchange = Mock(publish=AsyncMock())
    interactor = Mock()

    await handle_message(
        cast("AbstractIncomingMessage", message),
        cast("AbstractExchange", exchange),
        cast("ProcessAssetInteractor", interactor),
        cast("AssetServiceClient", Mock()),
    )

    interactor.execute.assert_called_once()
    message.ack.assert_awaited_once()
    exchange.publish.assert_not_awaited()


@pytest.mark.asyncio
async def test_worker_preserves_incoming_trace_in_processing_thread(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = TracerProvider()
    tracer = provider.get_tracer("test")

    def get_test_tracer(_name: str) -> trace.Tracer:
        return tracer

    monkeypatch.setattr(trace, "get_tracer", get_test_tracer)
    with tracer.start_as_current_span("upload") as parent:
        headers = carrier()
        expected_trace = parent.get_span_context().trace_id
    message = Mock(
        body=b'{"version":1,"asset_id":"asset","object_key":"key","content_type":"text/plain"}',
        headers=headers,
        ack=AsyncMock(),
    )
    observed: list[int] = []

    def process(_: ProcessAssetMessage) -> None:
        callback_context = TraceContextTextMapPropagator().extract(carrier())
        observed.append(
            trace.get_current_span(callback_context).get_span_context().trace_id
        )

    interactor = Mock(execute=Mock(side_effect=process))

    await handle_message(
        cast("AbstractIncomingMessage", message),
        cast("AbstractExchange", Mock()),
        cast("ProcessAssetInteractor", interactor),
        cast("AssetServiceClient", Mock()),
    )

    assert observed == [expected_trace]
    message.ack.assert_awaited_once()
    provider.shutdown()


@pytest.mark.asyncio
async def test_failed_retry_publication_does_not_acknowledge_original() -> None:
    message = Mock(body=b"original", headers={})
    message.ack = AsyncMock()
    exchange = Mock(publish=AsyncMock(side_effect=ConnectionError))

    with pytest.raises(ConnectionError):
        await publish_for_retry(
            cast("AbstractIncomingMessage", message), cast("AbstractExchange", exchange)
        )

    message.ack.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(("retries", "destination"), [(0, "asset.process"), (3, "dead")])
async def test_retries_are_bounded_before_acknowledging(
    retries: int, destination: str
) -> None:
    message = Mock(body=b"original", headers={"x-retry-count": retries})
    message.ack = AsyncMock()
    exchange = Mock(publish=AsyncMock())

    await publish_for_retry(
        cast("AbstractIncomingMessage", message), cast("AbstractExchange", exchange)
    )

    assert exchange.publish.call_args.kwargs["routing_key"] == destination
    assert exchange.publish.call_args.kwargs["mandatory"] is True
    message.ack.assert_awaited_once()


@pytest.mark.regression
async def test_failed_cleanup_is_retained_even_after_processing_retry_limit() -> None:
    message = Mock(
        body=b'{"version":1,"asset_id":"asset","object_key":"key","content_type":"text/plain","operation":"delete"}',
        headers={"x-retry-count": 4},
        ack=AsyncMock(),
    )
    exchange = Mock(publish=AsyncMock())
    interactor = Mock(execute=Mock(side_effect=OSError("Storage unavailable")))
    client = Mock()

    await handle_message(
        cast("AbstractIncomingMessage", message),
        cast("AbstractExchange", exchange),
        cast("ProcessAssetInteractor", interactor),
        cast("AssetServiceClient", client),
    )

    assert exchange.publish.call_args.kwargs["routing_key"] == "asset.process"
    client.mark_failed.assert_not_called()
    message.ack.assert_awaited_once()


async def test_malformed_delivery_is_parked_without_processing() -> None:
    message = Mock(body=b"invalid json", headers={}, ack=AsyncMock())
    exchange = Mock(publish=AsyncMock())
    interactor = Mock()

    await handle_message(
        cast("AbstractIncomingMessage", message),
        cast("AbstractExchange", exchange),
        cast("ProcessAssetInteractor", interactor),
        cast("AssetServiceClient", Mock()),
    )

    assert exchange.publish.call_args.kwargs["routing_key"] == "dead"
    interactor.execute.assert_not_called()
    message.ack.assert_awaited_once()
