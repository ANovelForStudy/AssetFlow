"""Authenticated listing delivery adapter."""

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.collaboration.application.contracts import Workspace
from src.contexts.collaboration.application.service import Collaboration
from src.presentation.security import actor, authenticate


@get("/assets/workspaces", guards=[authenticate])
@inject
async def listing(
    request: Request[object, object, State], service: FromDishka[Collaboration]
) -> list[Workspace]:
    return await service.workspaces(actor(request))
