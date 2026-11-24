"""Authenticated collections_creation delivery adapter."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, post
from litestar.datastructures import State

from src.contexts.collaboration.application.contracts import (
    Collection,
)
from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.presentation.collections.creation.schemas import Name
from src.presentation.security import actor, authenticate


@post("/assets/workspaces/{workspace_id:uuid}/collections", guards=[authenticate])
@inject
async def collections_creation(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    workspace_id: UUID,
    data: Name,
) -> Collection:
    return await service.create_collection(actor(request), workspace_id, data.name)
