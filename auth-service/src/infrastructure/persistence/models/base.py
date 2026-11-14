"""Auth-service-owned relational metadata."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Metadata root for migrations."""
