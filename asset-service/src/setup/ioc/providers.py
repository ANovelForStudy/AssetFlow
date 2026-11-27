"""Dishka providers for configuration, persistence adapters, and interactors."""

from collections.abc import AsyncIterable

import aio_pika
import boto3
import httpx
from botocore.config import Config
from dishka import Provider, Scope, provide
from pymongo import AsyncMongoClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.contexts.asset.application.authorization import AssetAuthorization
from src.contexts.asset.application.contracts import (
    AssetRepository,
    ProcessingTaskPublisher,
)
from src.contexts.asset.application.deletion import DeleteAsset
from src.contexts.asset.application.interactors import (
    GetAssetInteractor,
    ListOwnerAssetsInteractor,
    RecordProcessingResultInteractor,
    RegisterAssetInteractor,
)
from src.contexts.asset.application.metadata import MetadataReader, ReadMetadata
from src.contexts.asset.application.search import AssetSearch, SearchAssets
from src.contexts.asset.application.storage import BinaryStorage
from src.contexts.asset.application.trash import Trash
from src.contexts.asset.application.upload import Upload
from src.contexts.asset.application.versions import Versions
from src.contexts.asset.infrastructure.metadata.client import MongoMetadata
from src.contexts.asset.infrastructure.outbox.publisher import OutboxPublisher
from src.contexts.asset.infrastructure.persistence import SQLAlchemyAssetRepository
from src.contexts.asset.infrastructure.search.client import ElasticsearchSearch
from src.contexts.asset.infrastructure.storage import S3Storage
from src.contexts.collaboration.application.catalog import CollectionCatalog
from src.contexts.collaboration.application.contracts import CollaborationRepository
from src.contexts.collaboration.application.service import Collaboration
from src.contexts.collaboration.infrastructure.repository import SQLCollaboration
from src.setup.config import Settings


class CoreProvider(Provider):
    """Provide long-lived configuration and database infrastructure."""

    @provide(scope=Scope.APP)
    def settings(self) -> Settings:
        """Read the runtime settings once for the application lifetime."""
        return Settings.from_environment()

    @provide(scope=Scope.APP)
    async def engine(self, settings: Settings) -> AsyncIterable[AsyncEngine]:
        """Create and dispose the asynchronous SQLAlchemy engine."""
        engine = create_async_engine(settings.database_url)
        yield engine
        await engine.dispose()

    @provide(scope=Scope.APP)
    def session_factory(self, engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
        """Build sessions bound to the service database engine."""
        return async_sessionmaker(engine, expire_on_commit=False)

    @provide(scope=Scope.APP)
    async def processing_exchange(
        self,
        settings: Settings,
    ) -> AsyncIterable[aio_pika.abc.AbstractExchange]:
        """Open the durable exchange shared with the processing worker."""
        connection = await aio_pika.connect_robust(settings.broker_url)
        channel = await connection.channel()
        exchange = await channel.declare_exchange(
            "asset.events",
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        queue = await channel.declare_queue("asset.process", durable=True)
        await queue.bind(exchange, routing_key="asset.process")
        yield exchange
        await connection.close()

    @provide(scope=Scope.REQUEST)
    async def session(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> AsyncIterable[AsyncSession]:
        """Yield one transaction-capable session per HTTP request."""
        async with session_factory() as session:
            yield session


class AssetProvider(Provider):
    """Provide context-specific adapters and application interactors."""

    collaboration = provide(Collaboration, scope=Scope.REQUEST)
    collection_catalog = provide(CollectionCatalog, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def collaboration_repository(self, session: AsyncSession) -> CollaborationRepository:
        return SQLCollaboration(session)

    @provide(scope=Scope.REQUEST)
    def authorization(self, service: Collaboration) -> AssetAuthorization:
        return service

    versions = provide(Versions, scope=Scope.REQUEST)
    trash = provide(Trash, scope=Scope.REQUEST)
    delete_asset = provide(DeleteAsset, scope=Scope.REQUEST)
    search_assets = provide(SearchAssets, scope=Scope.REQUEST)
    read_metadata = provide(ReadMetadata, scope=Scope.REQUEST)

    @provide(scope=Scope.APP)
    async def metadata_client(self, settings: Settings) -> AsyncIterable[MongoMetadata]:
        """Own the asynchronous client for the private analysis document store."""
        async with AsyncMongoClient[dict[str, object]](
            settings.mongo_url, serverSelectionTimeoutMS=5_000
        ) as client:
            yield MongoMetadata(client["assetflow"]["analyses"])

    @provide(scope=Scope.APP)
    def metadata_port(self, store: MongoMetadata) -> MetadataReader:
        return store

    @provide(scope=Scope.APP)
    async def search_client(
        self, settings: Settings
    ) -> AsyncIterable[ElasticsearchSearch]:
        async with httpx.AsyncClient(
            base_url=settings.search_url,
            auth=("elastic", settings.search_password),
            timeout=5,
        ) as client:
            yield ElasticsearchSearch(client)

    @provide(scope=Scope.APP)
    def search_port(self, search: ElasticsearchSearch) -> AssetSearch:
        return search

    @provide(scope=Scope.REQUEST)
    def repository(self, session: AsyncSession) -> AssetRepository:
        """Bind the asset repository port to SQLAlchemy persistence."""
        return SQLAlchemyAssetRepository(session)

    @provide(scope=Scope.REQUEST)
    def task_publisher(
        self,
        session: AsyncSession,
    ) -> ProcessingTaskPublisher:
        """Bind task scheduling to the transactional outbox adapter."""
        return OutboxPublisher(session)

    @provide(scope=Scope.APP)
    def storage(self, settings: Settings) -> BinaryStorage:
        client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name="us-east-1",
            config=Config(s3={"addressing_style": "path"}),
        )
        return S3Storage(client, settings.s3_bucket)

    @provide(scope=Scope.REQUEST)
    def upload(
        self,
        storage: BinaryStorage,
        register: RegisterAssetInteractor,
        authorization: AssetAuthorization,
    ) -> Upload:
        return Upload(storage, register, authorization)

    @provide(scope=Scope.REQUEST)
    def register_asset_interactor(
        self,
        repository: AssetRepository,
        task_publisher: ProcessingTaskPublisher,
        authorization: AssetAuthorization,
    ) -> RegisterAssetInteractor:
        """Construct the asset registration workflow."""
        return RegisterAssetInteractor(repository, task_publisher, authorization)

    @provide(scope=Scope.REQUEST)
    def get_asset_interactor(self, repository: AssetRepository) -> GetAssetInteractor:
        """Construct the asset lookup workflow."""
        return GetAssetInteractor(repository)

    @provide(scope=Scope.REQUEST)
    def list_owner_assets_interactor(
        self,
        repository: AssetRepository,
    ) -> ListOwnerAssetsInteractor:
        """Construct the owner's catalogue workflow."""
        return ListOwnerAssetsInteractor(repository)

    @provide(scope=Scope.REQUEST)
    def record_processing_result_interactor(
        self,
        repository: AssetRepository,
    ) -> RecordProcessingResultInteractor:
        """Construct the worker-result workflow."""
        return RecordProcessingResultInteractor(repository)
