"""Delete private asset metadata and enqueue storage cleanup."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, delete
from litestar.datastructures import State

from src.contexts.asset.application.deletion import DeleteAsset
from src.presentation.security import actor, authenticate


@delete("/assets/{asset_id:uuid}", guards=[authenticate], status_code=204)
@inject
async def deletion(
    asset_id: UUID,
    request: Request[object, object, State],
    interactor: FromDishka[DeleteAsset],
) -> None:
    await interactor.execute(actor(request), asset_id)
