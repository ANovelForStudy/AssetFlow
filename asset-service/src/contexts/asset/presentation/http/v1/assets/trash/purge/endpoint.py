"""Authorized asset lifecycle endpoint."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, delete
from litestar.datastructures import State

from src.contexts.asset.application.trash import Trash
from src.presentation.security import actor, authenticate


@delete("/assets/{asset_id:uuid}/purge", guards=[authenticate], status_code=204)
@inject
async def trash_purge(
    request: Request[object, object, State], asset_id: UUID, service: FromDishka[Trash]
) -> None:
    await service.purge(actor(request), asset_id)
