"""Complete an external login and hand control back to first-party PKCE."""

import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.identity.application.errors import AuthenticationError
from src.contexts.oauth.domain.pkce import fingerprint
from src.infrastructure.federation.client import exchange
from src.infrastructure.federation.configuration import providers
from src.infrastructure.federation.schemas import Transaction
from src.infrastructure.persistence.federation import FederationStore
from src.infrastructure.persistence.identity import IdentityStore
from src.presentation.http.cookies import credential
from src.presentation.http.dependencies import runtime, session
from src.setup.runtime import Runtime

router = APIRouter()


@router.get("/providers/{name}/callback")
async def callback(
    name: str,
    request: Request,
    app: Annotated[Runtime, Depends(runtime)],
    connection: Annotated[AsyncSession, Depends(session)],
) -> RedirectResponse:
    state = request.query_params.get("state", "")
    provider = providers(app.settings).get(name)
    if (
        not state
        or provider is None
        or not hmac.compare_digest(state, request.cookies.get("af_oauth", ""))
    ):
        message = "Invalid external login state"
        raise AuthenticationError(message)
    stored = await app.valkey.getdel(f"oauth:{fingerprint(state)}")
    if stored is None:
        message = "External login expired or consumed"
        raise AuthenticationError(message)
    transaction = Transaction.model_validate_json(stored)
    if transaction.provider != name:
        message = "External login provider mismatch"
        raise AuthenticationError(message)
    identity = await exchange(
        provider,
        request.query_params.get("code", ""),
        f"{app.settings.issuer}/providers/{name}/callback",
        transaction,
    )
    user_id = await FederationStore(connection).resolve(identity)
    await IdentityStore(connection).principal(user_id)
    login = await app.browser.create(user_id)
    response = RedirectResponse(
        app.settings.origin + "/login?external=complete", status_code=302
    )
    credential(response, app.settings, "af_login", login, 600)
    response.delete_cookie("af_oauth", path="/api/auth")
    response.headers["Cache-Control"] = "no-store"
    return response
