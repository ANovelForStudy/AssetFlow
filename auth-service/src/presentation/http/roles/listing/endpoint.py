"""List roles and the supported permission catalogue."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.access_control.application.contracts import RoleView
from src.contexts.identity.application.contracts import Principal
from src.infrastructure.persistence.administration import AdministrationStore
from src.presentation.http.dependencies import principal, require, session

router = APIRouter()


@router.get("/roles")
async def listing(
    subject: Annotated[Principal, Depends(principal)],
    connection: Annotated[AsyncSession, Depends(session)],
) -> list[RoleView]:
    require(subject, "roles:read")
    return await AdministrationStore(connection).roles()
