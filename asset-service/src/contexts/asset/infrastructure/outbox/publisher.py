"""Stage an event in the same SQL transaction as the new asset."""

from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

import msgspec
from sqlalchemy.dialects.postgresql import insert

from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.infrastructure.metadata.model import MetadataRecord
from src.contexts.asset.infrastructure.outbox.model import OutboxRecord
from src.contexts.asset.infrastructure.search.model import SearchRecord
from src.infrastructure.telemetry import carrier

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class OutboxPublisher:
    """Commit metadata and event atomically, without a database/broker dual write."""

    def __init__(self, session: "AsyncSession") -> None:
        self._session = session

    async def publish(
        self,
        *,
        asset_id: UUID,
        object_key: str,
        content_type: str,
        version_id: UUID | None = None,
    ) -> None:
        body = msgspec.json.encode({
            "version": 1,
            "trace": carrier(),
            "asset_id": str(asset_id),
            "version_id": str(version_id or asset_id),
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
        asset.initialize_version()
        for version in asset.versions:
            await self._session.execute(
                insert(MetadataRecord)
                .values(asset_id=version.id, body=None)
                .on_conflict_do_update(index_elements=["asset_id"], set_={"body": None})
            )
            body = msgspec.json.encode({
                "version": 1,
                "operation": "delete",
                "trace": carrier(),
                "asset_id": str(asset.id),
                "version_id": str(version.id),
                "object_key": version.object_key,
                "content_type": version.content_type,
            })
            self._session.add(
                OutboxRecord(id=uuid4(), body=body, created_at=datetime.now(UTC))
            )
        await self._session.execute(
            insert(SearchRecord).values(asset_id=asset.id).on_conflict_do_nothing()
        )
        await self._session.commit()
