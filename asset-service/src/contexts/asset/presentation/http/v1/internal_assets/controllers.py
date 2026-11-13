"""Private Litestar controller receiving worker processing results."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, post

from src.contexts.asset.application.interactors import (
    RecordProcessingResultCommand,
    RecordProcessingResultInteractor,
)
from src.contexts.asset.presentation.http.v1.assets.schemas import AssetResponse
from src.contexts.asset.presentation.http.v1.internal_assets.schemas import (
    ProcessingResultRequest,
)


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
    ) -> AssetResponse:
        """Persist an idempotent ready or failed processing result."""
        asset = await interactor.execute(
            RecordProcessingResultCommand(
                asset_id=asset_id,
                status=data.status,
                preview_object_key=data.preview_object_key,
                processing_error=data.processing_error,
            )
        )
        return AssetResponse.from_domain(asset)
