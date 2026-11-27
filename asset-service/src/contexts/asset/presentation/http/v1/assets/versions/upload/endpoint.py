"""Authorized asset lifecycle endpoint."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, post
from litestar.datastructures import State
from litestar.exceptions import ClientException

from src.contexts.asset.application.upload import MAX_UPLOAD_BYTES
from src.contexts.asset.application.versions import Versions
from src.contexts.asset.domain.version import Version
from src.presentation.security import actor, authenticate


@post(
    "/assets/{asset_id:uuid}/versions",
    guards=[authenticate],
    status_code=201,
    request_max_body_size=MAX_UPLOAD_BYTES,
)
@inject
async def versions_upload(
    request: Request[object, object, State],
    asset_id: UUID,
    filename: str,
    service: FromDishka[Versions],
) -> Version:
    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > MAX_UPLOAD_BYTES:
            raise ClientException("File too large", status_code=413)
    return await service.upload(
        actor(request),
        asset_id,
        filename,
        request.headers.get("content-type", ""),
        bytes(content),
    )
