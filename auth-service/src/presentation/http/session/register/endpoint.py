"""Public member registration endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.identity.application.contracts import Principal
from src.contexts.identity.application.register import Register
from src.infrastructure.persistence.identity import IdentityStore
from src.presentation.http.dependencies import csrf, runtime, session
from src.presentation.http.session.register.schemas import RegistrationRequest
from src.setup.runtime import Runtime

router = APIRouter()


@router.post("/session/register", status_code=201, dependencies=[Depends(csrf)])
async def register(
    data: RegistrationRequest,
    request: Request,
    app: Annotated[Runtime, Depends(runtime)],
    connection: Annotated[AsyncSession, Depends(session)],
) -> Principal:
    address = request.client.host if request.client else "unknown"
    if not await app.browser.allow_attempt(f"register:{address}"):
        raise HTTPException(status_code=429, detail="Too many attempts")
    return await Register(IdentityStore(connection), app.hasher).execute(
        email=str(data.email),
        username=data.username,
        password=data.password,
    )
