"""HTTP authentication and request-scoped dependency providers."""

import hmac
from collections.abc import AsyncIterator
from typing import Annotated, cast
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.identity.application.contracts import Principal
from src.contexts.identity.application.errors import AuthenticationError
from src.infrastructure.persistence.grants import GrantStore
from src.infrastructure.persistence.identity import IdentityStore
from src.setup.runtime import Runtime

bearer = HTTPBearer(auto_error=False)


def runtime(request: Request) -> Runtime:
    return cast("Runtime", request.app.state.runtime)


async def session(
    app: Annotated[Runtime, Depends(runtime)],
) -> AsyncIterator[AsyncSession]:
    async with app.sessions() as connection:
        yield connection


async def principal(
    app: Annotated[Runtime, Depends(runtime)],
    connection: Annotated[AsyncSession, Depends(session)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Principal:
    if credentials is None:
        message = "Bearer token required"
        raise AuthenticationError(message)
    claims = app.signer.decode(credentials.credentials)
    try:
        user_id, session_id = UUID(claims.sub), UUID(claims.sid)
    except ValueError as error:
        message = "Invalid access token"
        raise AuthenticationError(message) from error
    if not await GrantStore(connection).active(session_id, user_id):
        message = "Session expired or revoked"
        raise AuthenticationError(message)
    return await IdentityStore(connection).principal(user_id)


def csrf(request: Request, app: Annotated[Runtime, Depends(runtime)]) -> None:
    """Require a same-origin request and double-submit token on cookie writes."""
    cookie = request.cookies.get("af_csrf", "")
    header = request.headers.get("x-csrf-token", "")
    if (
        request.headers.get("origin") != app.settings.origin
        or not cookie
        or not hmac.compare_digest(cookie, header)
    ):
        raise HTTPException(status_code=403, detail="CSRF validation failed")


def require(principal: Principal, permission: str) -> None:
    if permission not in principal.permissions:
        raise HTTPException(status_code=403, detail="Permission denied")
