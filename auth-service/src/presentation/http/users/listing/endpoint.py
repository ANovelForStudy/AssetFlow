"""List identities for access administration."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.access_control.application.contracts import UserView
from src.contexts.identity.application.contracts import Principal
from src.infrastructure.persistence.administration import AdministrationStore
from src.presentation.http.dependencies import principal, require, session

router = APIRouter()


@router.get("/users")
async def listing(
    subject: Annotated[Principal, Depends(principal)],
    connection: Annotated[AsyncSession, Depends(session)],
) -> list[UserView]:
    require(subject, "users:read")
    return await AdministrationStore(connection).users()
