"""Durable processing intent committed with asset metadata."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, LargeBinary, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from src.contexts.asset.infrastructure.persistence import Base


class OutboxRecord(Base):
    """A publish-confirmed event is deleted only after RabbitMQ accepts it."""

    __tablename__ = "outbox"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    body: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
