"""Create a short browser login session for authorization-code issuance."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.identity.application.login import Login
from src.infrastructure.persistence.identity import IdentityStore
from src.presentation.http.cookies import credential
from src.presentation.http.dependencies import csrf, runtime, session
from src.presentation.http.session.login.schemas import LoginRequest
from src.setup.runtime import Runtime

router = APIRouter()


@router.post("/session/login", dependencies=[Depends(csrf)])
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    app: Annotated[Runtime, Depends(runtime)],
    connection: Annotated[AsyncSession, Depends(session)],
) -> dict[str, str]:
    address = request.client.host if request.client else "unknown"
    if not await app.browser.allow_attempt(f"login:{address}"):
        raise HTTPException(status_code=429, detail="Too many attempts")
    subject = await Login(IdentityStore(connection), app.hasher, app.dummy_hash).execute(
        email=str(data.email),
        password=data.password,
    )
    token = await app.browser.create(subject.id)
    credential(response, app.settings, "af_login", token, 600)
    response.headers["Cache-Control"] = "no-store"
    return {"status": "authenticated"}
