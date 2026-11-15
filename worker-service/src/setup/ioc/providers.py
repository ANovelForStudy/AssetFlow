"""Dishka composition root for RabbitMQ task execution."""

import boto3
from botocore.config import Config
from dishka import Provider, Scope, provide
from mypy_boto3_s3 import S3Client

from src.application.process_asset_interactor import ProcessAssetInteractor
from src.infrastructure.analysis import MetadataExtractor
from src.infrastructure.asset_service_client import AssetServiceClient
from src.infrastructure.image_preview_generator import ImagePreviewGenerator
from src.infrastructure.object_storage import ObjectStorage
from src.setup.config import Settings


class WorkerProvider(Provider):
    """Provide worker collaborators with application-lifetime scope."""

    @provide(scope=Scope.APP)
    def settings(self) -> Settings:
        """Read worker configuration once at process startup."""
        return Settings.from_environment()

    @provide(scope=Scope.APP)
    def s3_client(self, settings: Settings) -> S3Client:
        """Build a path-addressed S3 client for local or production storage."""
        return boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name="us-east-1",
            config=Config(s3={"addressing_style": "path"}),
        )

    @provide(scope=Scope.APP)
    def storage(self, client: S3Client, settings: Settings) -> ObjectStorage:
        """Bind object-storage use to the configured bucket."""
        return ObjectStorage(client, settings.s3_bucket)

    @provide(scope=Scope.APP)
    def asset_service_client(self, settings: Settings) -> AssetServiceClient:
        """Build the internal callback client."""
        return AssetServiceClient(settings.asset_service_url, settings.worker_token)

    @provide(scope=Scope.APP)
    def preview_generator(self) -> ImagePreviewGenerator:
        """Provide the deterministic Pillow preview adapter."""
        return ImagePreviewGenerator()

    @provide(scope=Scope.APP)
    def process_asset_interactor(
        self,
        storage: ObjectStorage,
        preview_generator: ImagePreviewGenerator,
        asset_service_client: AssetServiceClient,
    ) -> ProcessAssetInteractor:
        """Assemble the asset-processing workflow."""
        return ProcessAssetInteractor(
            storage, preview_generator, asset_service_client, MetadataExtractor()
        )
