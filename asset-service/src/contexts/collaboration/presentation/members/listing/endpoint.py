"""Authenticated members_listing delivery adapter."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.collaboration.application.contracts import (
    Member,
)
from src.contexts.collaboration.application.service import Collaboration
from src.presentation.security import actor, authenticate


@get("/assets/workspaces/{workspace_id:uuid}/members", guards=[authenticate])
@inject
async def members_listing(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    workspace_id: UUID,
) -> list[Member]:
    return await service.members(actor(request), workspace_id)
