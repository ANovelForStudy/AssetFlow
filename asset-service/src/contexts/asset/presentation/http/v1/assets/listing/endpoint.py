"""List only assets owned by the authenticated user."""

from typing import Annotated

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State
from litestar.params import Parameter

from src.contexts.asset.application.search import SearchAssets
from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.presentation.security import actor, authenticate


@get("/assets", guards=[authenticate])
@inject
async def listing(
    request: Request[object, object, State],
    searcher: FromDishka[SearchAssets],
    limit: int = 50,
    offset: int = 0,
    search_text: Annotated[str, Parameter(query="query")] = "",
) -> list[AssetResponse]:
    """Return a bounded page without accepting client-controlled owner IDs."""
    subject = actor(request)
    subject.require("assets:read")
    assets = await searcher.execute(subject, search_text.strip(), limit, offset)
    return [AssetResponse.from_domain(asset) for asset in assets]
