"""Delivery acknowledgement must follow confirmed processing or durable parking."""

from typing import TYPE_CHECKING, cast
from unittest.mock import AsyncMock, Mock

import pytest

from src.presentation.rabbitmq.consumer import handle_message, publish_for_retry

if TYPE_CHECKING:
    from aio_pika.abc import AbstractExchange, AbstractIncomingMessage

    from src.application.process_asset_interactor import ProcessAssetInteractor
    from src.infrastructure.asset_service_client import AssetServiceClient


@pytest.mark.asyncio
async def test_successful_processing_acknowledges_delivery() -> None:
    message = Mock(
        body=b'{"version":1,"asset_id":"asset","object_key":"key","content_type":"text/plain"}'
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
