"""Direct RabbitMQ consumer for asynchronous asset processing."""

import asyncio

import aio_pika
import httpx
import msgspec
from PIL import UnidentifiedImageError
from PIL.Image import DecompressionBombError
from botocore.exceptions import BotoCoreError, ClientError
from dishka import make_container
from loguru import logger
from opentelemetry import metrics, trace
from opentelemetry.trace import SpanKind
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from src.application.dto import ProcessAssetMessage
from src.application.errors import UnsupportedAssetError
from src.application.process_asset_interactor import ProcessAssetInteractor
from src.infrastructure.asset_service_client import AssetServiceClient
from src.infrastructure.telemetry import start_telemetry
from src.setup.config import Settings
from src.setup.ioc.providers import WorkerProvider
from src.setup.logging import configure_logging

MAX_RETRIES = 3
EVENTS_EXCHANGE = "asset.events"
RETRY_EXCHANGE = "asset.retry"
PROCESSING_QUEUE = "asset.process"
RETRY_QUEUE = "asset.process.retry"
RETRY_DELAY_MS = 2_000


async def publish_for_retry(
    message: aio_pika.abc.AbstractIncomingMessage,
    retry_exchange: aio_pika.abc.AbstractExchange,
    *,
    forever: bool = False,
) -> None:
    """Acknowledge a failed delivery after parking a durable retry copy."""
    headers = dict(message.headers or {})
    retries = headers.get("x-retry-count", 0)
    retry_count = retries if isinstance(retries, int) else 0
    headers["x-retry-count"] = min(retry_count + 1, MAX_RETRIES + 1)
    await retry_exchange.publish(
        aio_pika.Message(
            body=message.body,
            content_type="application/json",
            headers=headers,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        ),
        routing_key=PROCESSING_QUEUE if forever or retry_count < MAX_RETRIES else "dead",
        mandatory=True,
    )
    await message.ack()


async def handle_message(
    message: aio_pika.abc.AbstractIncomingMessage,
    retry_exchange: aio_pika.abc.AbstractExchange,
    interactor: ProcessAssetInteractor,
    asset_service_client: AssetServiceClient,
) -> None:
    """Continue the producer trace across a durable RabbitMQ delivery."""
    headers = {
        key: value
        for key, value in message.headers.items()
        if key in {"traceparent", "tracestate"} and isinstance(value, str)
    }
    with trace.get_tracer("assetflow.worker").start_as_current_span(
        "asset.process",
        context=TraceContextTextMapPropagator().extract(headers),
        kind=SpanKind.CONSUMER,
        record_exception=False,
        set_status_on_exception=False,
    ):
        await _handle_message(message, retry_exchange, interactor, asset_service_client)
        metrics.get_meter("assetflow.worker").create_counter(
            "assetflow.worker.deliveries"
        ).add(1)


async def _handle_message(
    message: aio_pika.abc.AbstractIncomingMessage,
    retry_exchange: aio_pika.abc.AbstractExchange,
    interactor: ProcessAssetInteractor,
    asset_service_client: AssetServiceClient,
) -> None:
    """Execute one message with durable retry and an explicit terminal callback."""
    try:
        payload = msgspec.json.decode(message.body, type=ProcessAssetMessage)
    except msgspec.DecodeError:
        logger.warning("Malformed processing message; parking for inspection")
        await retry_exchange.publish(
            aio_pika.Message(
                message.body, delivery_mode=aio_pika.DeliveryMode.PERSISTENT
            ),
            routing_key="dead",
            mandatory=True,
        )
        await message.ack()
        return

    try:
        await asyncio.to_thread(interactor.execute, payload)
    except (
        UnsupportedAssetError,
        UnidentifiedImageError,
        DecompressionBombError,
        OSError,
        ValueError,
    ):
        await _report_processing_failure(
            message, retry_exchange, asset_service_client, payload
        )
    except (BotoCoreError, ClientError, httpx.HTTPError):
        headers = message.headers or {}
        retries = headers.get("x-retry-count", 0)
        retry_count = retries if isinstance(retries, int) else 0
        if retry_count >= MAX_RETRIES and payload.operation != "delete":
            try:
                await asyncio.to_thread(
                    asset_service_client.mark_failed,
                    asset_id=payload.asset_id,
                    version_id=payload.version_id,
                    processing_error="Processing dependencies remained unavailable",
                )
            except httpx.HTTPError:
                await publish_for_retry(message, retry_exchange)
            else:
                await message.ack()
            return
        await publish_for_retry(
            message, retry_exchange, forever=payload.operation == "delete"
        )
    else:
        await message.ack()
        logger.bind(asset_id=payload.asset_id).info("Asset processing completed")


async def _report_processing_failure(
    message: aio_pika.abc.AbstractIncomingMessage,
    retry_exchange: aio_pika.abc.AbstractExchange,
    asset_service_client: AssetServiceClient,
    payload: ProcessAssetMessage,
) -> None:
    """Retain cleanup deliveries; report terminal content errors to the asset API."""
    if payload.operation == "delete":
        await publish_for_retry(message, retry_exchange, forever=True)
        return
    try:
        await asyncio.to_thread(
            asset_service_client.mark_failed,
            asset_id=payload.asset_id,
            version_id=payload.version_id,
            processing_error="The original could not be processed",
        )
    except httpx.HTTPError:
        await publish_for_retry(message, retry_exchange)
    else:
        await message.ack()


async def _consume() -> None:
    """Declare topology and consume tasks until the process is stopped."""
    settings = Settings.from_environment()
    container = make_container(WorkerProvider())
    interactor = container.get(ProcessAssetInteractor)
    asset_service_client = container.get(AssetServiceClient)
    connection = await aio_pika.connect_robust(settings.broker_url)

    try:
        channel = await connection.channel(publisher_confirms=True, on_return_raises=True)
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
        dead_queue = await channel.declare_queue("asset.process.dead", durable=True)
        await dead_queue.bind(retry_exchange, routing_key="dead")

        logger.info("Consuming {} from RabbitMQ", PROCESSING_QUEUE)
        async with queue.iterator() as iterator:
            async for message in iterator:
                await handle_message(
                    message,
                    retry_exchange,
                    interactor,
                    asset_service_client,
                )
    finally:
        await connection.close()
        asset_service_client.close()
        container.close()


def run_worker() -> None:
    """Run the RabbitMQ consumer as the worker-service process."""
    configure_logging()
    telemetry = start_telemetry("worker-service")
    try:
        asyncio.run(_consume())
    finally:
        if telemetry is not None:
            telemetry.close()
