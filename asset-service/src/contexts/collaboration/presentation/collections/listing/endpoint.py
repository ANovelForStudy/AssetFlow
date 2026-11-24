"""Authenticated collections_listing delivery adapter."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.collaboration.application.contracts import (
    Collection,
)
from src.contexts.collaboration.application.service import Collaboration
from src.presentation.security import actor, authenticate


@get("/assets/workspaces/{workspace_id:uuid}/collections", guards=[authenticate])
@inject
async def collections_listing(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    workspace_id: UUID,
) -> list[Collection]:
    return await service.collections(actor(request), workspace_id)
