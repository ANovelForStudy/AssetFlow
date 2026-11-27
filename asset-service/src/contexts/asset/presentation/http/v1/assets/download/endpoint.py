"""Download authorized content through the same-origin gateway."""

from urllib.parse import quote
from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, Response, get
from litestar.datastructures import State
from litestar.exceptions import NotFoundException

from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.interactors import GetAssetInteractor
from src.contexts.asset.application.storage import BinaryStorage
from src.presentation.security import actor, authenticate


@get("/assets/{asset_id:uuid}/content", guards=[authenticate])
@inject
async def download(  # ruff: ignore[too-many-arguments] - Explicit framework dependencies and query fields.
    asset_id: UUID,
    request: Request[object, object, State],
    interactor: FromDishka[GetAssetInteractor],
    authorization: FromDishka[AssetAuthorization],
    storage: FromDishka[BinaryStorage],
    *,
    preview: bool = False,
    version_id: UUID | None = None,
) -> Response[bytes]:
    """Send originals as attachments and generated WebP previews inline."""
    asset = await interactor.execute(asset_id)
    await authorization.require_asset(actor(request), asset, "assets:read")
    version = asset.version(version_id) if version_id is not None else None
    key = (
        (version.preview_object_key if preview else version.object_key)
        if version
        else (
            asset.preview_object_key.value
            if preview and asset.preview_object_key
            else (None if preview else asset.object_key.value)
        )
    )
    if key is None:
        raise NotFoundException("Preview unavailable")
    content = await storage.read(key)
    filename = quote(version.filename if version else asset.original_filename.value)
    disposition = "inline" if preview else f"attachment; filename*=UTF-8''{filename}"
    return Response(
        content,
        media_type="image/webp" if preview else "application/octet-stream",
        headers={
            "Content-Disposition": disposition,
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
