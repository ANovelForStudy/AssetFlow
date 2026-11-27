"""Private Litestar controller receiving worker processing results."""

import hmac
from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, post
from litestar.datastructures import State
from litestar.exceptions import NotAuthorizedException

from src.contexts.asset.application.interactors import (
    RecordProcessingResultCommand,
    RecordProcessingResultInteractor,
)
from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.contexts.asset.presentation.http.v1.internal_assets.schemas import (
    ProcessingResultRequest,
)
from src.setup.config import Settings


class InternalAssetsController(Controller):
    """Accept callbacks from trusted background processing workers."""

    path = "/internal/assets"
    tags = ("Internal",)

    @post(path="/{asset_id:uuid}/processing-result")
    @inject
    async def record_processing_result(
        self,
        asset_id: UUID,
        data: ProcessingResultRequest,
        interactor: FromDishka[RecordProcessingResultInteractor],
        settings: FromDishka[Settings],
        request: Request[object, object, State],
    ) -> AssetResponse:
        """Persist an idempotent ready or failed processing result."""
        if not hmac.compare_digest(
            request.headers.get("x-worker-token", ""), settings.worker_token
        ):
            raise NotAuthorizedException("Worker authentication required")
        if (
            data.preview_object_key is not None
            and data.preview_object_key
            != f"previews/{data.version_id or asset_id}/thumbnail.webp"
        ):
            raise ValueError("Invalid preview key")
        asset = await interactor.execute(
            RecordProcessingResultCommand(
                asset_id=asset_id,
                version_id=data.version_id,
                status=data.status,
                preview_object_key=data.preview_object_key,
                processing_error=data.processing_error,
                analysis=data.analysis,
            )
        )
        return AssetResponse.from_domain(asset)
