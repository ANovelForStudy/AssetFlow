"""Authorized asset lifecycle endpoint."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, post
from litestar.datastructures import State

from src.contexts.asset.application.trash import Trash
from src.presentation.security import actor, authenticate


@post("/assets/{asset_id:uuid}/restore", guards=[authenticate], status_code=200)
@inject
async def trash_restoration(
    request: Request[object, object, State], asset_id: UUID, service: FromDishka[Trash]
) -> None:
    await service.restore(actor(request), asset_id)
