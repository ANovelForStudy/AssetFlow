"""Authenticated members_assignment delivery adapter."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, put
from litestar.datastructures import State

from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.presentation.members.assignment.schemas import Assignment
from src.presentation.security import actor, authenticate


@put(
    "/assets/workspaces/{workspace_id:uuid}/members/{user_id:uuid}",
    guards=[authenticate],
    status_code=204,
)
@inject
async def members_assignment(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    workspace_id: UUID,
    user_id: UUID,
    data: Assignment,
) -> None:
    await service.assign(actor(request), workspace_id, user_id, data.role)
