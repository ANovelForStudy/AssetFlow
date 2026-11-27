"""Expose effective resource actions to the user interface."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.interactors import GetAssetInteractor
from src.presentation.security import actor, authenticate


@get("/assets/{asset_id:uuid}/permissions", guards=[authenticate])
@inject
async def permissions(
    request: Request[object, object, State],
    asset_id: UUID,
    authorization: FromDishka[AssetAuthorization],
    interactor: FromDishka[GetAssetInteractor],
) -> list[str]:
    asset = await interactor.execute(asset_id)
    subject = actor(request)
    await authorization.require_asset(subject, asset, "assets:read")
    result = ["assets:read"]
    for permission in (
        "assets:delete",
        "assets:upload",
        "assets:restore",
        "assets:purge",
    ):
        try:
            await authorization.require_asset(subject, asset, permission)
        except PermissionError:
            continue
        result.append(permission)
    return result
