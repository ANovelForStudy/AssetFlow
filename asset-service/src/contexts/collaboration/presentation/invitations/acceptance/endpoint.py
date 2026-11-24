"""Authenticated invitations_acceptance delivery adapter."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, post
from litestar.datastructures import State

from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.presentation.invitations.acceptance.schemas import (
    Acceptance,
)
from src.presentation.security import actor, authenticate


@post("/assets/invitations/accept", guards=[authenticate])
@inject
async def invitations_acceptance(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    data: Acceptance,
) -> dict[str, UUID]:
    return {"workspace_id": await service.accept(actor(request), data.token)}
