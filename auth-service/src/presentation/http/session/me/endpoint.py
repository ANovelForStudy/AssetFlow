"""Read the live principal used by frontend and resource services."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from src.contexts.identity.application.contracts import Principal
from src.presentation.http.dependencies import principal

router = APIRouter()


@router.get("/session/me")
async def me(
    response: Response, subject: Annotated[Principal, Depends(principal)]
) -> Principal:
    response.headers["Cache-Control"] = "no-store"
    return subject
