"""At-least-once outbox relay with publisher confirms and SKIP LOCKED."""

import asyncio
from typing import TYPE_CHECKING

import aio_pika
import msgspec
from loguru import logger
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from src.contexts.asset.infrastructure.outbox.model import OutboxRecord

if TYPE_CHECKING:
    from aio_pika.abc import HeadersType
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


async def relay(sessions: "async_sessionmaker[AsyncSession]", broker_url: str) -> None:
    """Reconnect on transport failures; retain rows until confirmed delivery."""
    while True:
        try:
            await _connected_relay(sessions, broker_url)
        except (OSError, aio_pika.exceptions.AMQPException, SQLAlchemyError):
            logger.warning("Outbox dependency unavailable; retrying")
            await asyncio.sleep(3)


async def _connected_relay(
    sessions: "async_sessionmaker[AsyncSession]", broker_url: str
) -> None:
    connection = await aio_pika.connect_robust(broker_url)
    async with connection:
        channel = await connection.channel(publisher_confirms=True, on_return_raises=True)
        exchange = await channel.declare_exchange(
            "asset.events", aio_pika.ExchangeType.TOPIC, durable=True
        )
        queue = await channel.declare_queue("asset.process", durable=True)
        await queue.bind(exchange, routing_key="asset.process")
        while True:
            async with sessions() as session, session.begin():
                records = await session.scalars(
                    select(OutboxRecord)
                    .order_by(OutboxRecord.created_at)
                    .limit(20)
                    .with_for_update(skip_locked=True)
                )
                for record in records:
                    payload = msgspec.json.decode(record.body, type=dict[str, object])
                    trace_headers = msgspec.convert(
                        payload.get("trace", {}), type=dict[str, str]
                    )
                    headers: HeadersType = dict(trace_headers)
                    await exchange.publish(
                        aio_pika.Message(
                            record.body,
                            message_id=str(record.id),
                            headers=headers,
                            content_type="application/json",
                            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                        ),
                        routing_key="asset.process",
                        mandatory=True,
                    )
                    await session.delete(record)
            await asyncio.sleep(1)
