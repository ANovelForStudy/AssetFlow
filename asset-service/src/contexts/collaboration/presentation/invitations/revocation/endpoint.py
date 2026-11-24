"""Authenticated invitations_revocation delivery adapter."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, delete
from litestar.datastructures import State

from src.contexts.collaboration.application.service import Collaboration
from src.presentation.security import actor, authenticate


@delete(
    "/assets/workspaces/{workspace_id:uuid}/invitations/{invitation_id:uuid}",
    guards=[authenticate],
    status_code=204,
)
@inject
async def invitations_revocation(
    request: Request[object, object, State],
    service: FromDishka[Collaboration],
    workspace_id: UUID,
    invitation_id: UUID,
) -> None:
    await service.revoke(actor(request), workspace_id, invitation_id)
