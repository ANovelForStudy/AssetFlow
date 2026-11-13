"""Dishka providers for configuration, persistence adapters, and interactors."""

from collections.abc import AsyncIterable

import aio_pika
from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.contexts.asset.application.contracts import (
    AssetRepository,
    ProcessingTaskPublisher,
)
from src.contexts.asset.application.interactors import (
    GetAssetInteractor,
    ListOwnerAssetsInteractor,
    RecordProcessingResultInteractor,
    RegisterAssetInteractor,
)
from src.contexts.asset.infrastructure.persistence import SQLAlchemyAssetRepository
from src.contexts.asset.infrastructure.task_publisher import (
    RabbitMQProcessingTaskPublisher,
)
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

    @provide(scope=Scope.REQUEST)
    def repository(self, session: AsyncSession) -> AssetRepository:
        """Bind the asset repository port to SQLAlchemy persistence."""
        return SQLAlchemyAssetRepository(session)

    @provide(scope=Scope.REQUEST)
    def task_publisher(
        self,
        processing_exchange: aio_pika.abc.AbstractExchange,
    ) -> ProcessingTaskPublisher:
        """Bind application publishing to the broker adapter."""
        return RabbitMQProcessingTaskPublisher(processing_exchange)

    @provide(scope=Scope.REQUEST)
    def register_asset_interactor(
        self,
        repository: AssetRepository,
        task_publisher: ProcessingTaskPublisher,
    ) -> RegisterAssetInteractor:
        """Construct the asset registration workflow."""
        return RegisterAssetInteractor(repository, task_publisher)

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
