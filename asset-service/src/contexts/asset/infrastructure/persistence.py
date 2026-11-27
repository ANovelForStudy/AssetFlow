"""SQLAlchemy implementation of the asset repository port."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

import msgspec
from sqlalchemy import DateTime, Integer, String, Uuid, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from src.contexts.asset.application.analysis import Analysis
from src.contexts.asset.domain.entities import Asset
from src.contexts.asset.domain.value_objects import (
    AssetId,
    AssetSize,
    AssetStatus,
    MimeType,
    ObjectKey,
    OriginalFilename,
    OwnerId,
)
from src.contexts.asset.domain.version import Version
from src.contexts.asset.infrastructure.base import Base
from src.contexts.asset.infrastructure.metadata.model import MetadataRecord
from src.contexts.asset.infrastructure.search.model import SearchRecord
from src.contexts.asset.infrastructure.versions.model import VersionRecord
from src.contexts.collaboration.infrastructure.models import BindingRecord


class AssetModel(Base):
    """Persistence representation of an asset aggregate."""

    __tablename__ = "assets"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    owner_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), index=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int] = mapped_column(Integer)
    object_key: Mapped[str] = mapped_column(String(1024), unique=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    preview_object_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    processing_error: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    current_version_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    purge_after: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )


class SQLAlchemyAssetRepository:
    """Store and restore aggregates using one request-scoped SQLAlchemy session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def private_identifiers(self, owner_id: UUID) -> list[UUID]:
        result = await self._session.scalars(
            select(AssetModel.id)
            .where(
                AssetModel.owner_id == owner_id,
                AssetModel.deleted_at.is_(None),
                ~AssetModel.id.in_(select(BindingRecord.asset_id)),
            )
            .order_by(AssetModel.id)
            .limit(10_001)
        )
        return list(result)

    async def add(self, asset: Asset) -> None:
        """Flush metadata into the transaction shared with the processing outbox."""
        asset.initialize_version()
        self._session.add(self._to_model(asset))
        await self._session.flush()
        await self._save_versions(asset)

    async def list_collection(
        self, collection_id: UUID, identifiers: list[UUID] | None, limit: int, offset: int
    ) -> list[Asset]:
        statement = (
            select(AssetModel)
            .join(BindingRecord, BindingRecord.asset_id == AssetModel.id)
            .where(
                BindingRecord.collection_id == collection_id,
                AssetModel.deleted_at.is_(None),
            )
        )
        if identifiers is not None:
            statement = statement.where(AssetModel.id.in_(identifiers))
        rows = await self._session.scalars(
            statement
            .order_by(AssetModel.created_at.desc(), AssetModel.id)
            .limit(limit)
            .offset(offset)
        )
        assets = [self._to_domain(row) for row in rows]
        if identifiers is not None:
            indexed: dict[UUID, Asset] = {asset.id: asset for asset in assets}
            return [indexed[key] for key in identifiers if key in indexed]
        return assets

    async def get(self, asset_id: AssetId) -> Asset | None:
        """Find one asset and map it back to the domain aggregate."""
        model = await self._session.get(AssetModel, asset_id, with_for_update=True)
        if model is None:
            return None
        asset = self._to_domain(model)
        records = await self._session.scalars(
            select(VersionRecord)
            .where(VersionRecord.asset_id == asset.id)
            .order_by(VersionRecord.number)
        )
        asset.versions = [msgspec.json.decode(row.body, type=Version) for row in records]
        return asset

    async def update(
        self,
        asset: Asset,
        *,
        analysis: Analysis | None = None,
        version_id: UUID | None = None,
    ) -> None:
        """Persist a changed aggregate and commit its transaction."""
        await self._session.merge(self._to_model(asset))
        await self._save_versions(asset)
        await self._session.execute(
            insert(SearchRecord).values(asset_id=asset.id).on_conflict_do_nothing()
        )
        if analysis is not None:
            body = msgspec.json.encode(analysis)
            await self._session.execute(
                insert(MetadataRecord)
                .values(
                    asset_id=version_id or asset.current_version_id or asset.id, body=body
                )
                .on_conflict_do_update(index_elements=["asset_id"], set_={"body": body})
            )
        await self._session.commit()

    async def _save_versions(self, asset: Asset) -> None:
        for version in asset.versions:
            await self._session.merge(
                VersionRecord(
                    id=version.id,
                    asset_id=asset.id,
                    number=version.number,
                    body=msgspec.json.encode(version),
                )
            )
        await self._session.flush()

    async def stage(self, asset: Asset) -> None:
        """Stage revisions without committing the outbox transaction."""
        await self._session.merge(self._to_model(asset))
        await self._save_versions(asset)

    async def trash(
        self, owner_id: UUID, collection_id: UUID | None, limit: int, offset: int
    ) -> list[Asset]:
        statement = select(AssetModel).where(AssetModel.deleted_at.is_not(None))
        if collection_id is None:
            statement = statement.where(
                AssetModel.owner_id == owner_id,
                ~AssetModel.id.in_(select(BindingRecord.asset_id)),
            )
        else:
            statement = statement.join(
                BindingRecord, BindingRecord.asset_id == AssetModel.id
            ).where(BindingRecord.collection_id == collection_id)
        rows = await self._session.scalars(
            statement
            .order_by(AssetModel.deleted_at.desc(), AssetModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [self._to_domain(row) for row in rows]

    async def remove(self, asset: Asset) -> None:
        model = await self._session.get(AssetModel, asset.id, with_for_update=True)
        if model is not None:
            await self._session.delete(model)
            await self._session.flush()

    async def list_by_ids(self, owner_id: UUID, identifiers: list[UUID]) -> list[Asset]:
        records = await self._session.scalars(
            select(AssetModel).where(
                AssetModel.owner_id == owner_id,
                AssetModel.deleted_at.is_(None),
                ~AssetModel.id.in_(select(BindingRecord.asset_id)),
                AssetModel.id.in_(identifiers),
            )
        )
        assets = {record.id: self._to_domain(record) for record in records}
        return [assets[identifier] for identifier in identifiers if identifier in assets]

    async def list_by_owner(
        self,
        owner_id: OwnerId,
        *,
        limit: int,
        offset: int,
    ) -> Sequence[Asset]:
        """Return a stable page of one owner's most recently created assets."""
        statement = (
            select(AssetModel)
            .where(
                AssetModel.owner_id == owner_id,
                AssetModel.deleted_at.is_(None),
                ~AssetModel.id.in_(select(BindingRecord.asset_id)),
            )
            .order_by(AssetModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.scalars(statement)
        return tuple(self._to_domain(model) for model in result)

    @staticmethod
    def _to_model(asset: Asset) -> AssetModel:
        return AssetModel(
            id=asset.id,
            owner_id=asset.owner_id,
            original_filename=asset.original_filename.value,
            content_type=asset.content_type.value,
            size_bytes=asset.size.value,
            object_key=asset.object_key.value,
            status=asset.status.value,
            preview_object_key=(
                asset.preview_object_key.value
                if asset.preview_object_key is not None
                else None
            ),
            processing_error=asset.processing_error,
            created_at=asset.created_at,
            updated_at=asset.updated_at,
            current_version_id=asset.current_version_id,
            deleted_at=asset.deleted_at,
            purge_after=asset.purge_after,
        )

    @staticmethod
    def _to_domain(model: AssetModel) -> Asset:
        return Asset(
            id=AssetId(model.id),
            owner_id=OwnerId(model.owner_id),
            original_filename=OriginalFilename(model.original_filename),
            content_type=MimeType(model.content_type),
            size=AssetSize(model.size_bytes),
            object_key=ObjectKey(model.object_key),
            status=AssetStatus(model.status),
            preview_object_key=(
                ObjectKey(model.preview_object_key)
                if model.preview_object_key is not None
                else None
            ),
            processing_error=model.processing_error,
            created_at=model.created_at,
            updated_at=model.updated_at,
            current_version_id=model.current_version_id,
            deleted_at=model.deleted_at,
            purge_after=model.purge_after,
        )
