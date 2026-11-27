"""Read typed technical metadata through the asset authorization boundary."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Request, get
from litestar.datastructures import State

from src.contexts.asset.application.analysis import Analysis
from src.contexts.asset.application.metadata import ReadMetadata
from src.presentation.security import actor, authenticate


@get("/assets/{asset_id:uuid}/metadata", guards=[authenticate])
@inject
async def metadata(
    asset_id: UUID,
    request: Request[object, object, State],
    interactor: FromDishka[ReadMetadata],
    version_id: UUID | None = None,
) -> Analysis | None:
    """Return metadata, or null while processing or projection is pending."""
    return await interactor.execute(actor(request), asset_id, version_id)
