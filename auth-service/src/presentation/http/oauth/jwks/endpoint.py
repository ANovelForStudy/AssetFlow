"""Publish only the public JWT verification key."""

from typing import Annotated

from fastapi import APIRouter, Depends

from src.presentation.http.dependencies import runtime
from src.setup.runtime import Runtime

router = APIRouter()


@router.get("/.well-known/jwks.json")
async def jwks(app: Annotated[Runtime, Depends(runtime)]) -> dict[str, object]:
    return app.signer.jwks()
