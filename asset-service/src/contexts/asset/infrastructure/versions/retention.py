"""Schedule expired histories for durable worker cleanup."""

import asyncio
from datetime import UTC, datetime

from loguru import logger
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.contexts.asset.domain.value_objects import AssetId
from src.contexts.asset.infrastructure.outbox.publisher import OutboxPublisher
from src.contexts.asset.infrastructure.persistence import (
    AssetModel,
    SQLAlchemyAssetRepository,
)


async def expire_batch(sessions: async_sessionmaker[AsyncSession]) -> None:
    """Lock one due aggregate per transaction so recovery and purge cannot race."""
    for _ in range(20):
        async with sessions() as session:
            identifier = await session.scalar(
                select(AssetModel.id)
                .where(AssetModel.purge_after <= datetime.now(UTC))
                .order_by(AssetModel.purge_after)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if identifier is None:
                return
            repository = SQLAlchemyAssetRepository(session)
            asset = await repository.get(AssetId(identifier))
            if asset is not None:
                await repository.remove(asset)
                await OutboxPublisher(session).cleanup(asset)
                logger.bind(asset_id=str(identifier)).info(
                    "Expired asset scheduled for permanent cleanup"
                )


async def retain(sessions: async_sessionmaker[AsyncSession]) -> None:
    """Retry database outages; worker delivery remains transactional and durable."""
    while True:
        try:
            await expire_batch(sessions)
        except SQLAlchemyError:
            logger.warning("Retention database unavailable; retrying")
        await asyncio.sleep(60)
