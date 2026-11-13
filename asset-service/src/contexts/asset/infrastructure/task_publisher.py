"""RabbitMQ adapter publishing versioned worker task messages."""

from uuid import UUID

import aio_pika
import msgspec


class RabbitMQProcessingTaskPublisher:
    """Publish processing jobs without importing worker-service code."""

    def __init__(self, exchange: aio_pika.abc.AbstractExchange) -> None:
        self._exchange = exchange

    async def publish(
        self,
        *,
        asset_id: UUID,
        object_key: str,
        content_type: str,
    ) -> None:
        """Send the stable JSON message contract to the processing queue."""
        payload = {
            "version": 1,
            "asset_id": str(asset_id),
            "object_key": object_key,
            "content_type": content_type,
        }
        await self._exchange.publish(
            aio_pika.Message(
                body=msgspec.json.encode(payload),
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key="asset.process",
        )
