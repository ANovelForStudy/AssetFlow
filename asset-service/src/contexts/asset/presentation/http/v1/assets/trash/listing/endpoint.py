"""Authorized asset lifecycle endpoint."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.asset.application.trash import Trash
from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.presentation.security import actor, authenticate


@get("/assets/trash", guards=[authenticate])
@inject
async def trash_listing(
    request: Request[object, object, State],
    service: FromDishka[Trash],
    collection_id: UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[AssetResponse]:
    return [
        AssetResponse.from_domain(asset)
        for asset in await service.listing(actor(request), collection_id, limit, offset)
    ]
