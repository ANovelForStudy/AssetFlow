"""Litestar controllers for the versioned asset catalogue API."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, get, post
from litestar.status_codes import HTTP_201_CREATED

from src.contexts.asset.application.interactors import (
    GetAssetInteractor,
    ListOwnerAssetsInteractor,
    ListOwnerAssetsQuery,
    RegisterAssetCommand,
    RegisterAssetInteractor,
)
from src.contexts.asset.presentation.http.v1.assets.schemas import (
    AssetResponse,
    RegisterAssetRequest,
)


class AssetsController(Controller):
    """Expose asset registration and catalogue read operations."""

    path = "/assets"
    tags = ("Assets",)

    @post(path="/", status_code=HTTP_201_CREATED)
    @inject
    async def register_asset(
        self,
        data: RegisterAssetRequest,
        interactor: FromDishka[RegisterAssetInteractor],
    ) -> AssetResponse:
        """Register metadata for an object stored by the upload boundary."""
        asset = await interactor.execute(
            RegisterAssetCommand(
                owner_id=data.owner_id,
                original_filename=data.original_filename,
                content_type=data.content_type,
                size_bytes=data.size_bytes,
                object_key=data.object_key,
            )
        )
        return AssetResponse.from_domain(asset)

    @get(path="/{asset_id:uuid}")
    @inject
    async def get_asset(
        self,
        asset_id: UUID,
        interactor: FromDishka[GetAssetInteractor],
    ) -> AssetResponse:
        """Return one asset's metadata by identifier."""
        return AssetResponse.from_domain(await interactor.execute(asset_id))

    @get(path="/")
    @inject
    async def list_assets(
        self,
        owner_id: UUID,
        interactor: FromDishka[ListOwnerAssetsInteractor],
        limit: int = 50,
        offset: int = 0,
    ) -> list[AssetResponse]:
        """List a bounded page of assets for one owner."""
        assets = await interactor.execute(
            ListOwnerAssetsQuery(
                owner_id=owner_id,
                limit=limit,
                offset=offset,
            )
        )
        return [AssetResponse.from_domain(asset) for asset in assets]
