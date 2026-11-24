"""Authenticated invitations_creation delivery adapter."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, post
from litestar.datastructures import State

from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.presentation.invitations.creation.schemas import (
    Assignment,
)
from src.presentation.security import actor, authenticate


@post("/assets/workspaces/{workspace_id:uuid}/invitations", guards=[authenticate])
@inject
async def invitations_creation(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    workspace_id: UUID,
    data: Assignment,
) -> dict[str, str]:
    if data.role is None:
        raise ValueError("Invitation role required")
    return {"token": await service.invite(actor(request), workspace_id, data.role)}
