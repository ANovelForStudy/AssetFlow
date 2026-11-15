"""Declarative metadata shared only by asset-service persistence adapters."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Root of service-owned SQLAlchemy models."""
