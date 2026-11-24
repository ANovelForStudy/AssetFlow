"""Read asset metadata after checking ownership and permissions."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.interactors import GetAssetInteractor
from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.presentation.security import actor, authenticate


@get("/assets/{asset_id:uuid}", guards=[authenticate])
@inject
async def detail(
    asset_id: UUID,
    request: Request[object, object, State],
    interactor: FromDishka[GetAssetInteractor],
    authorization: FromDishka[AssetAuthorization],
) -> AssetResponse:
    """Return one accessible asset."""
    asset = await interactor.execute(asset_id)
    await authorization.require_asset(actor(request), asset, "assets:read")
    return AssetResponse.from_domain(asset)
