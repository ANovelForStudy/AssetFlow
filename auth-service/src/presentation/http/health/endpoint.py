"""Dependency-aware readiness endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.presentation.http.dependencies import runtime, session
from src.setup.runtime import Runtime

router = APIRouter()


@router.get("/health")
async def health(
    connection: Annotated[AsyncSession, Depends(session)],
    app: Annotated[Runtime, Depends(runtime)],
) -> dict[str, str]:
    await connection.execute(text("SELECT 1"))
    await app.valkey.ping()
    return {"status": "ready"}
