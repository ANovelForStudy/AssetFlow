"""Authorized asset lifecycle endpoint."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, post
from litestar.datastructures import State

from src.contexts.asset.application.versions import Versions
from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.presentation.security import actor, authenticate


@post(
    "/assets/{asset_id:uuid}/versions/{version_id:uuid}/select",
    guards=[authenticate],
    status_code=200,
)
@inject
async def versions_selection(
    request: Request[object, object, State],
    asset_id: UUID,
    version_id: UUID,
    service: FromDishka[Versions],
) -> AssetResponse:
    return AssetResponse.from_domain(
        await service.select(actor(request), asset_id, version_id)
    )
