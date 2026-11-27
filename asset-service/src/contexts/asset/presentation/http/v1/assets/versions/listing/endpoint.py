"""Authorized asset lifecycle endpoint."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.asset.application.versions import Versions
from src.contexts.asset.domain.version import Version
from src.presentation.security import actor, authenticate


@get("/assets/{asset_id:uuid}/versions", guards=[authenticate])
@inject
async def versions_listing(
    request: Request[object, object, State],
    asset_id: UUID,
    service: FromDishka[Versions],
    limit: int = 50,
    offset: int = 0,
) -> list[Version]:
    return await service.listing(actor(request), asset_id, limit, offset)
