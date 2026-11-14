"""Exchange codes and rotate refresh cookies without exposing them to JavaScript."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.oauth.application.tokens import Tokens
from src.infrastructure.persistence.grants import GrantStore
from src.infrastructure.persistence.identity import IdentityStore
from src.presentation.http.cookies import credential
from src.presentation.http.dependencies import csrf, runtime, session
from src.presentation.http.oauth.token.schemas import TokenRequest, TokenResponse
from src.setup.runtime import Runtime

router = APIRouter()


@router.post("/oauth/token", dependencies=[Depends(csrf)])
async def token(
    request: Request,
    response: Response,
    app: Annotated[Runtime, Depends(runtime)],
    connection: Annotated[AsyncSession, Depends(session)],
    data: Annotated[TokenRequest, Form()],
) -> TokenResponse:
    if data.client_id != app.settings.client_id:
        raise HTTPException(status_code=400, detail="Invalid client")
    service = Tokens(GrantStore(connection), IdentityStore(connection), app.signer)
    if data.grant_type == "authorization_code":
        pair = await service.exchange(
            code=data.code,
            client_id=data.client_id,
            redirect_uri=data.redirect_uri,
            verifier=data.code_verifier,
        )
    elif data.grant_type == "refresh_token":
        pair = await service.refresh(request.cookies.get("af_refresh", ""))
    else:
        raise HTTPException(status_code=400, detail="Unsupported grant type")
    credential(response, app.settings, "af_refresh", pair.refresh_token, 604_800)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(access_token=pair.access_token, expires_in=pair.expires_in)
