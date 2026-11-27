"""Refresh the search projection independently of processing delivery."""

import asyncio
from typing import TYPE_CHECKING

import httpx
from loguru import logger
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from src.contexts.asset.infrastructure.persistence import AssetModel
from src.contexts.asset.infrastructure.search.client import INDEX, ElasticsearchSearch
from src.contexts.asset.infrastructure.search.model import SearchRecord

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


async def project(
    sessions: "async_sessionmaker[AsyncSession]", search: ElasticsearchSearch
) -> None:
    initialized = False
    while True:
        try:
            await search.ensure_index()
            async with sessions() as session, session.begin():
                await refresh_batch(session, search, initialize=not initialized)
            initialized = True
        except (httpx.HTTPError, SQLAlchemyError):
            logger.warning("Search projection unavailable; retaining pending changes")
        await asyncio.sleep(2)


async def refresh_batch(
    session: "AsyncSession", search: ElasticsearchSearch, *, initialize: bool
) -> None:
    """Commit intents only after Elasticsearch accepts the current asset state."""
    if initialize:
        await session.execute(
            insert(SearchRecord)
            .from_select(["asset_id"], select(AssetModel.id))
            .on_conflict_do_nothing()
        )
    records = await session.scalars(
        select(SearchRecord).limit(50).with_for_update(skip_locked=True)
    )
    for record in records:
        asset = await session.get(AssetModel, record.asset_id)
        path = f"/{INDEX}/_doc/{record.asset_id}"
        if asset is None or asset.deleted_at is not None:
            response = await search.client.delete(path)
            if response.status_code != httpx.codes.NOT_FOUND:
                response.raise_for_status()
        else:
            response = await search.client.put(
                path,
                json={
                    "owner_id": str(asset.owner_id),
                    "filename": asset.original_filename,
                    "content_type": asset.content_type,
                },
            )
            response.raise_for_status()
        await session.delete(record)
