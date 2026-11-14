"""Create or replace a custom role's permissions."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.access_control.application.manage import ManageAccess
from src.contexts.identity.application.contracts import Principal
from src.infrastructure.persistence.administration import AdministrationStore
from src.presentation.http.dependencies import principal, session
from src.presentation.http.roles.save.schemas import RoleRequest

router = APIRouter()


@router.put("/roles/{name}")
async def save(
    name: str,
    data: RoleRequest,
    subject: Annotated[Principal, Depends(principal)],
    connection: Annotated[AsyncSession, Depends(session)],
) -> dict[str, str]:
    await ManageAccess(AdministrationStore(connection)).role(
        subject, name, frozenset(data.permissions)
    )
    return {"status": "saved"}
