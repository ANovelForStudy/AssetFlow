"""Role and membership persistence."""

from uuid import UUID

from sqlalchemy import JSON, Boolean, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.persistence.models.base import Base


class RoleRecord(Base):
    """Named capability set managed by authorized administrators."""

    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(String(63), primary_key=True)
    permissions: Mapped[list[str]] = mapped_column(JSON)
    system: Mapped[bool] = mapped_column(Boolean, default=False)


class MembershipRecord(Base):
    """Many-to-many assignment with referential integrity."""

    __tablename__ = "memberships"

    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    role: Mapped[str] = mapped_column(
        String(63),
        ForeignKey("roles.name", ondelete="CASCADE"),
        primary_key=True,
    )
