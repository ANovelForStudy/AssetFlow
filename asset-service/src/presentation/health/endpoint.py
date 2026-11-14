"""Readiness endpoint for Docker and future orchestrators."""

from dishka.integrations.litestar import FromDishka, inject
from litestar import get
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@get("/health")
@inject
async def health(session: FromDishka[AsyncSession]) -> dict[str, str]:
    """Check the service-owned database connection."""
    await session.execute(text("SELECT 1"))
    return {"status": "ready"}
