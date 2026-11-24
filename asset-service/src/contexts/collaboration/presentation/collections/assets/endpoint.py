"""Read a collection without trusting projection permissions."""

from typing import Annotated
from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State
from litestar.params import Parameter

from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.contexts.collaboration.application.catalog import CollectionCatalog
from src.presentation.security import actor, authenticate


@get("/assets/collections/{collection_id:uuid}/assets", guards=[authenticate])
@inject
async def collection_assets(  # ruff: ignore[too-many-arguments] - Explicit framework dependencies and query fields.
    request: Request[object, object, State],
    collection_id: UUID,
    catalog: FromDishka[CollectionCatalog],
    *,
    limit: int = 50,
    offset: int = 0,
    search_text: Annotated[str, Parameter(query="query")] = "",
) -> list[AssetResponse]:
    assets = await catalog.execute(
        actor(request), collection_id, search_text.strip(), limit, offset
    )
    return [AssetResponse.from_domain(asset) for asset in assets]
