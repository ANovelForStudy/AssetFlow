"""Litestar application factory."""

from dishka import make_async_container
from dishka.integrations.litestar import setup_dishka
from litestar import Litestar, Request, Response
from litestar.datastructures import State
from litestar.status_codes import HTTP_404_NOT_FOUND

from src.contexts.asset.application.errors import AssetNotFoundError
from src.contexts.asset.application.metadata import MetadataUnavailableError
from src.contexts.asset.application.search import SearchUnavailableError
from src.contexts.asset.presentation.http.v1.assets.deletion.endpoint import deletion
from src.contexts.asset.presentation.http.v1.assets.detail.endpoint import detail
from src.contexts.asset.presentation.http.v1.assets.download.endpoint import download
from src.contexts.asset.presentation.http.v1.assets.listing.endpoint import listing
from src.contexts.asset.presentation.http.v1.assets.metadata.endpoint import metadata
from src.contexts.asset.presentation.http.v1.assets.permissions.endpoint import (
    permissions,
)
from src.contexts.asset.presentation.http.v1.assets.trash.listing.endpoint import (
    trash_listing,
)
from src.contexts.asset.presentation.http.v1.assets.trash.purge.endpoint import (
    trash_purge,
)
from src.contexts.asset.presentation.http.v1.assets.trash.restoration.endpoint import (
    trash_restoration,
)
from src.contexts.asset.presentation.http.v1.assets.upload.endpoint import upload
from src.contexts.asset.presentation.http.v1.assets.versions.listing.endpoint import (
    versions_listing,
)
from src.contexts.asset.presentation.http.v1.assets.versions.selection.endpoint import (
    versions_selection,
)
from src.contexts.asset.presentation.http.v1.assets.versions.upload.endpoint import (
    versions_upload,
)
from src.contexts.asset.presentation.http.v1.internal_assets.controllers import (
    InternalAssetsController,
)
from src.contexts.collaboration.presentation.routes import ROUTES
from src.presentation.health.endpoint import health
from src.presentation.telemetry import TelemetryMiddleware
from src.setup.ioc.providers import AssetProvider, CoreProvider
from src.setup.lifespan import lifespan


def asset_not_found_handler(
    _: Request[object, object, State],
    exc: AssetNotFoundError,
) -> Response[dict[str, str]]:
    """Translate a missing aggregate into a standard HTTP not-found response."""
    return Response(content={"detail": str(exc)}, status_code=HTTP_404_NOT_FOUND)


def create_app() -> Litestar:
    """Compose the HTTP delivery adapter and its Dishka container."""
    app = Litestar(
        middleware=[TelemetryMiddleware],
        route_handlers=[
            *ROUTES,
            versions_listing,
            versions_selection,
            versions_upload,
            trash_listing,
            trash_restoration,
            trash_purge,
            permissions,
            health,
            deletion,
            upload,
            listing,
            detail,
            metadata,
            download,
            InternalAssetsController,
        ],
        lifespan=[lifespan],
        exception_handlers={
            AssetNotFoundError: asset_not_found_handler,
            PermissionError: permission_handler,
            ValueError: validation_handler,
            SearchUnavailableError: search_unavailable_handler,
            MetadataUnavailableError: metadata_unavailable_handler,
        },
    )
    container = make_async_container(CoreProvider(), AssetProvider())
    setup_dishka(container=container, app=app)
    return app


def permission_handler(
    _: Request[object, object, State], __: PermissionError
) -> Response[dict[str, str]]:
    return Response({"detail": "Permission denied"}, status_code=403)


def metadata_unavailable_handler(
    _: Request[object, object, State], __: MetadataUnavailableError
) -> Response[dict[str, str]]:
    return Response({"detail": "Metadata temporarily unavailable"}, status_code=503)


def validation_handler(
    _: Request[object, object, State], __: ValueError
) -> Response[dict[str, str]]:
    return Response({"detail": "Invalid request"}, status_code=400)


def search_unavailable_handler(
    _: Request[object, object, State], __: SearchUnavailableError
) -> Response[dict[str, str]]:
    return Response(
        {"detail": "Search temporarily unavailable; please retry"}, status_code=503
    )
