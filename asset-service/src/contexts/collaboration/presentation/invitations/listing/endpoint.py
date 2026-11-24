"""Authenticated invitations_listing delivery adapter."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.collaboration.application.contracts import (
    Invitation,
)
from src.contexts.collaboration.application.service import Collaboration
from src.presentation.security import actor, authenticate


@get("/assets/workspaces/{workspace_id:uuid}/invitations", guards=[authenticate])
@inject
async def invitations_listing(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    workspace_id: UUID,
) -> list[Invitation]:
    return await service.invitations(actor(request), workspace_id)
