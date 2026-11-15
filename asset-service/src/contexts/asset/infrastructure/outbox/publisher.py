"""Stage an event in the same SQL transaction as the new asset."""

from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

import msgspec
from sqlalchemy.dialects.postgresql import insert

from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.infrastructure.outbox.model import OutboxRecord
from src.contexts.asset.infrastructure.search.model import SearchRecord

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class OutboxPublisher:
    """Commit metadata and event atomically, without a database/broker dual write."""

    def __init__(self, session: "AsyncSession") -> None:
        self._session = session

    async def publish(
        self, *, asset_id: UUID, object_key: str, content_type: str
    ) -> None:
        body = msgspec.json.encode({
            "version": 1,
            "asset_id": str(asset_id),
            "object_key": object_key,
            "content_type": content_type,
        })
        self._session.add(
            OutboxRecord(id=uuid4(), body=body, created_at=datetime.now(UTC))
        )
        await self._session.execute(
            insert(SearchRecord).values(asset_id=asset_id).on_conflict_do_nothing()
        )
        await self._session.commit()

    async def cleanup(self, asset: Asset) -> None:
        body = msgspec.json.encode({
            "version": 1,
            "operation": "delete",
            "asset_id": str(asset.id),
            "object_key": asset.object_key.value,
            "content_type": asset.content_type.value,
        })
        self._session.add(
            OutboxRecord(id=uuid4(), body=body, created_at=datetime.now(UTC))
        )
        await self._session.execute(
            insert(SearchRecord).values(asset_id=asset.id).on_conflict_do_nothing()
        )
        await self._session.commit()
