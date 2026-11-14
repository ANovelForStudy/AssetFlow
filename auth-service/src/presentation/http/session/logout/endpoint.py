"""Revoke device credentials and remove browser cookies."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.oauth.domain.pkce import fingerprint
from src.infrastructure.persistence.grants import GrantStore
from src.presentation.http.dependencies import csrf, runtime, session
from src.setup.runtime import Runtime

router = APIRouter()


@router.post("/session/logout", dependencies=[Depends(csrf)])
async def logout(
    request: Request,
    response: Response,
    connection: Annotated[AsyncSession, Depends(session)],
    app: Annotated[Runtime, Depends(runtime)],
) -> dict[str, str]:
    await GrantStore(connection).revoke(
        fingerprint(request.cookies.get("af_refresh", ""))
    )
    await app.browser.remove(request.cookies.get("af_login", ""))
    for name in ("af_refresh", "af_login"):
        response.delete_cookie(name, path="/api/auth")
    return {"status": "signed_out"}
