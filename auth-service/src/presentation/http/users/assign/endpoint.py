"""Replace an identity's roles."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.access_control.application.manage import ManageAccess
from src.contexts.identity.application.contracts import Principal
from src.infrastructure.persistence.administration import AdministrationStore
from src.presentation.http.dependencies import principal, session
from src.presentation.http.users.assign.schemas import AssignmentRequest

router = APIRouter()


@router.put("/users/{user_id}/roles")
async def assign(
    user_id: UUID,
    data: AssignmentRequest,
    subject: Annotated[Principal, Depends(principal)],
    connection: Annotated[AsyncSession, Depends(session)],
) -> dict[str, str]:
    await ManageAccess(AdministrationStore(connection)).assign(
        subject, user_id, tuple(data.roles)
    )
    return {"status": "saved"}
