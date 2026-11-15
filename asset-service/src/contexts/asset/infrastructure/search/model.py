"""Durable projection refresh requests, including deleted aggregates."""

from uuid import UUID

from sqlalchemy import Uuid
from sqlalchemy.orm import Mapped, mapped_column

from src.contexts.asset.infrastructure.persistence import Base


class SearchRecord(Base):
    __tablename__ = "search_outbox"
    asset_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
