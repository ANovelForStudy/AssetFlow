"""List only assets owned by the authenticated user."""

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.asset.application.interactors import (
    ListOwnerAssetsInteractor,
    ListOwnerAssetsQuery,
)
from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.presentation.security import actor, authenticate


@get("/assets", guards=[authenticate])
@inject
async def listing(
    request: Request[object, object, State],
    interactor: FromDishka[ListOwnerAssetsInteractor],
    limit: int = 50,
    offset: int = 0,
) -> list[AssetResponse]:
    """Return a bounded page without accepting client-controlled owner IDs."""
    subject = actor(request)
    subject.require("assets:read")
    assets = await interactor.execute(ListOwnerAssetsQuery(subject.id, limit, offset))
    return [AssetResponse.from_domain(asset) for asset in assets]
