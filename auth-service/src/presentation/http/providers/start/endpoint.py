"""Start a provider login bound to state, a browser cookie, nonce and PKCE."""

import secrets
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse

from src.contexts.oauth.domain.pkce import challenge, fingerprint
from src.infrastructure.federation.configuration import providers
from src.infrastructure.federation.schemas import Transaction
from src.presentation.http.cookies import credential
from src.presentation.http.dependencies import runtime
from src.setup.runtime import Runtime

router = APIRouter()


@router.get("/providers/{name}/start")
async def start(name: str, app: Annotated[Runtime, Depends(runtime)]) -> RedirectResponse:
    provider = providers(app.settings).get(name)
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not configured")
    state = secrets.token_urlsafe(32)
    transaction = Transaction(
        provider=name, verifier=secrets.token_urlsafe(48), nonce=secrets.token_urlsafe(32)
    )
    await app.valkey.set(
        f"oauth:{fingerprint(state)}", transaction.model_dump_json(), ex=300
    )
    query = urlencode({
        "client_id": provider.client_id,
        "redirect_uri": f"{app.settings.issuer}/providers/{name}/callback",
        "response_type": "code",
        "scope": provider.scope,
        "state": state,
        "nonce": transaction.nonce,
        "code_challenge": challenge(transaction.verifier),
        "code_challenge_method": "S256",
    })
    response = RedirectResponse(provider.authorization_url + "?" + query, status_code=302)
    credential(response, app.settings, "af_oauth", state, 300)
    response.headers["Cache-Control"] = "no-store"
    return response
