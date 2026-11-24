"""Receive a bounded raw file body and enqueue its processing atomically."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, post
from litestar.datastructures import State
from litestar.exceptions import ClientException

from src.contexts.asset.application.upload import MAX_UPLOAD_BYTES, Upload
from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.presentation.security import actor, authenticate


@post(
    "/assets",
    guards=[authenticate],
    status_code=201,
    request_max_body_size=MAX_UPLOAD_BYTES,
)
@inject
async def upload(
    request: Request[object, object, State],
    filename: str,
    interactor: FromDishka[Upload],
    collection_id: UUID | None = None,
) -> AssetResponse:
    """Upload a supported original; ownership comes from authentication."""
    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > MAX_UPLOAD_BYTES:
            raise ClientException("File too large", status_code=413)
    asset = await interactor.execute(
        actor(request),
        filename,
        request.headers.get("content-type", ""),
        bytes(content),
        collection_id,
    )
    return AssetResponse.from_domain(asset)
