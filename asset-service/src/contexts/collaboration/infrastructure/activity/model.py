"""SQLAlchemy mapping for append-only workspace activity."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.contexts.asset.infrastructure.base import Base


class ActivityRecord(Base):
    __tablename__ = "workspace_activity"
    __table_args__ = (
        Index("ix_workspace_activity_timeline", "workspace_id", "occurred_at", "id"),
    )

    id: Mapped[Annotated[UUID, mapped_column(primary_key=True)]]
    workspace_id: Mapped[Annotated[UUID, mapped_column(ForeignKey("workspaces.id"))]]
    occurred_at: Mapped[Annotated[datetime, mapped_column(DateTime(timezone=True))]]
    actor_id: Mapped[UUID]
    actor_name: Mapped[Annotated[str, mapped_column(Text)]]
    action: Mapped[Annotated[str, mapped_column(String(32))]]
    resource_id: Mapped[UUID]
    resource_label: Mapped[Annotated[str, mapped_column(String(255))] | None]
    previous_role: Mapped[Annotated[str, mapped_column(String(16))] | None]
    new_role: Mapped[Annotated[str, mapped_column(String(16))] | None]
