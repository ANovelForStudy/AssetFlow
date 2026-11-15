"""Durable document-store changes committed with the asset lifecycle."""

from uuid import UUID

from sqlalchemy import LargeBinary, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from src.contexts.asset.infrastructure.base import Base


class MetadataRecord(Base):
    """A null body represents deletion; no foreign key survives asset removal."""

    __tablename__ = "metadata_outbox"
    asset_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    body: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
