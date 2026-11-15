"""Project committed analysis documents with retryable, idempotent writes."""

import asyncio

from loguru import logger
from pymongo.errors import PyMongoError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.contexts.asset.infrastructure.metadata.client import MongoMetadata
from src.contexts.asset.infrastructure.metadata.model import MetadataRecord


async def project_batch(
    sessions: async_sessionmaker[AsyncSession], store: MongoMetadata
) -> None:
    """Remove SQL intents only after all locked document writes succeed."""
    async with sessions() as session, session.begin():
        records = await session.scalars(
            select(MetadataRecord).limit(50).with_for_update(skip_locked=True)
        )
        for record in records:
            await store.project(record.asset_id, record.body)
            await session.delete(record)


async def project_metadata(
    sessions: async_sessionmaker[AsyncSession],
    store: MongoMetadata,
) -> None:
    """Retain intents until MongoDB acknowledges their application."""
    while True:
        try:
            await project_batch(sessions, store)
        except (PyMongoError, SQLAlchemyError):
            logger.warning("Metadata projection unavailable; retaining pending changes")
        await asyncio.sleep(2)
