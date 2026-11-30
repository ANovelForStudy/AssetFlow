"""Authenticated listing of the activity within a workspace."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.collaboration.application.activity import ActivityPage, ActivityQuery
from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.domain.activity import Action
from src.presentation.security import actor, authenticate


@get("/assets/workspaces/{workspace_id:uuid}/activity", guards=[authenticate])
@inject
async def activity_listing(  # ruff: ignore[too-many-arguments] - Litestar documents each query parameter.
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    workspace_id: UUID,
    *,
    actor_id: UUID | None = None,
    action: Action | None = None,
    before: UUID | None = None,
    limit: int = 30,
) -> ActivityPage:
    """Return one page of authorized workspace activity."""
    query = ActivityQuery(actor_id=actor_id, action=action, before=before, limit=limit)
    return await service.activity(actor(request), workspace_id, query)
