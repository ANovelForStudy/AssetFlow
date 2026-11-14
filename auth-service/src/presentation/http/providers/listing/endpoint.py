"""Advertise only configured external sign-in providers."""

from typing import Annotated

from fastapi import APIRouter, Depends

from src.infrastructure.federation.configuration import providers
from src.presentation.http.dependencies import runtime
from src.setup.runtime import Runtime

router = APIRouter()


@router.get("/providers")
async def listing(app: Annotated[Runtime, Depends(runtime)]) -> list[str]:
    return list(providers(app.settings))
