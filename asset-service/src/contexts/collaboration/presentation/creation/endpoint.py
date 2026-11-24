"""Authenticated creation delivery adapter."""

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, post
from litestar.datastructures import State

from src.contexts.collaboration.application.contracts import Workspace
from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.presentation.creation.schemas import Name
from src.presentation.security import actor, authenticate


@post("/assets/workspaces", guards=[authenticate])
@inject
async def creation(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    data: Name,
) -> Workspace:
    return await service.create(actor(request), data.name)
