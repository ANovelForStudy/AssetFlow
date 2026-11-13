"""Direct RabbitMQ consumer for asynchronous asset processing."""

import asyncio
import logging

import aio_pika
import httpx
import msgspec
from PIL import UnidentifiedImageError
from botocore.exceptions import BotoCoreError, ClientError
from dishka import make_container

from src.application.dto import ProcessAssetMessage
from src.application.errors import UnsupportedAssetError
from src.application.process_asset_interactor import ProcessAssetInteractor
from src.infrastructure.asset_service_client import AssetServiceClient
from src.setup.config import Settings
from src.setup.ioc.providers import WorkerProvider

logger = logging.getLogger(__name__)
MAX_RETRIES = 3
EVENTS_EXCHANGE = "asset.events"
RETRY_EXCHANGE = "asset.retry"
PROCESSING_QUEUE = "asset.process"
RETRY_QUEUE = "asset.process.retry"
RETRY_DELAY_MS = 2_000


async def _publish_for_retry(
    message: aio_pika.abc.AbstractIncomingMessage,
    retry_exchange: aio_pika.abc.AbstractExchange,
) -> None:
    """Acknowledge a failed delivery after parking a durable retry copy."""
    headers = dict(message.headers or {})
    retries = headers.get("x-retry-count", 0)
    retry_count = retries if isinstance(retries, int) else 0
    headers["x-retry-count"] = retry_count + 1
    await retry_exchange.publish(
        aio_pika.Message(
            body=message.body,
            content_type="application/json",
            headers=headers,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        ),
        routing_key=PROCESSING_QUEUE,
    )
    await message.ack()


async def _handle_message(
    message: aio_pika.abc.AbstractIncomingMessage,
    retry_exchange: aio_pika.abc.AbstractExchange,
    interactor: ProcessAssetInteractor,
    asset_service_client: AssetServiceClient,
) -> None:
    """Execute one message with durable retry and an explicit terminal callback."""
    try:
        payload = msgspec.json.decode(message.body, type=ProcessAssetMessage)
    except msgspec.ValidationError:
        logger.exception("Discarding malformed asset.process message")
        await message.reject(requeue=False)
        return

    try:
        await asyncio.to_thread(interactor.execute, payload)
    except (UnsupportedAssetError, UnidentifiedImageError, OSError) as error:
        try:
            await asyncio.to_thread(
                asset_service_client.mark_failed,
                asset_id=payload.asset_id,
                processing_error=str(error),
            )
        except httpx.TransportError:
            await _publish_for_retry(message, retry_exchange)
        else:
            await message.ack()
    except (BotoCoreError, ClientError, httpx.TransportError) as error:
        headers = message.headers or {}
        retries = headers.get("x-retry-count", 0)
        retry_count = retries if isinstance(retries, int) else 0
        if retry_count >= MAX_RETRIES:
            await asyncio.to_thread(
                asset_service_client.mark_failed,
                asset_id=payload.asset_id,
                processing_error=f"Transient dependency failure: {error}",
            )
            await message.ack()
            return
        await _publish_for_retry(message, retry_exchange)


async def _consume() -> None:
    """Declare topology and consume tasks until the process is stopped."""
    settings = Settings.from_environment()
    container = make_container(WorkerProvider())
    interactor = container.get(ProcessAssetInteractor)
    asset_service_client = container.get(AssetServiceClient)
    connection = await aio_pika.connect_robust(settings.broker_url)

    try:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        events_exchange = await channel.declare_exchange(
            EVENTS_EXCHANGE,
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        retry_exchange = await channel.declare_exchange(
            RETRY_EXCHANGE,
            aio_pika.ExchangeType.DIRECT,
            durable=True,
        )
        queue = await channel.declare_queue(PROCESSING_QUEUE, durable=True)
        await queue.bind(events_exchange, routing_key=PROCESSING_QUEUE)
        retry_queue = await channel.declare_queue(
            RETRY_QUEUE,
            durable=True,
            arguments={
                "x-message-ttl": RETRY_DELAY_MS,
                "x-dead-letter-exchange": EVENTS_EXCHANGE,
                "x-dead-letter-routing-key": PROCESSING_QUEUE,
            },
        )
        await retry_queue.bind(retry_exchange, routing_key=PROCESSING_QUEUE)

        logger.info("Consuming %s from RabbitMQ", PROCESSING_QUEUE)
        async with queue.iterator() as iterator:
            async for message in iterator:
                await _handle_message(
                    message,
                    retry_exchange,
                    interactor,
                    asset_service_client,
                )
    finally:
        await connection.close()
        container.close()


def run_worker() -> None:
    """Run the RabbitMQ consumer as the worker-service process."""
    logging.basicConfig(level=logging.INFO)
    asyncio.run(_consume())
