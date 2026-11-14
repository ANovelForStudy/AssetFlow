"""Issue a code only for the explicitly registered first-party client."""

import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.oauth.application.contracts import CodeGrant
from src.contexts.oauth.domain.pkce import fingerprint
from src.infrastructure.persistence.grants import GrantStore
from src.infrastructure.persistence.identity import IdentityStore
from src.presentation.http.dependencies import runtime, session
from src.presentation.http.oauth.authorize.schemas import AuthorizationRequest
from src.setup.runtime import Runtime

router = APIRouter()


@router.get("/oauth/authorize")
async def authorize(
    request: Request,
    app: Annotated[Runtime, Depends(runtime)],
    connection: Annotated[AsyncSession, Depends(session)],
    data: Annotated[AuthorizationRequest, Query()],
) -> RedirectResponse:
    if (
        data.client_id != app.settings.client_id
        or data.redirect_uri != app.settings.redirect_uri
    ):
        raise HTTPException(status_code=400, detail="Invalid authorization request")
    user_id = await app.browser.subject(request.cookies.get("af_login", ""))
    await IdentityStore(connection).principal(user_id)
    code = secrets.token_urlsafe(48)
    await GrantStore(connection).save_code(
        CodeGrant(
            fingerprint(code),
            user_id,
            data.client_id,
            data.redirect_uri,
            data.code_challenge,
            datetime.now(UTC) + timedelta(seconds=60),
        )
    )
    response = RedirectResponse(
        data.redirect_uri + "?" + urlencode({"code": code, "state": data.state}),
        status_code=302,
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response
