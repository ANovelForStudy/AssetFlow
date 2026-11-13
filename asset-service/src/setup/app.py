"""Litestar application factory."""

from dishka import make_async_container
from dishka.integrations.litestar import setup_dishka
from litestar import Litestar, Request, Response
from litestar.datastructures import State
from litestar.status_codes import HTTP_404_NOT_FOUND

from src.contexts.asset.application.errors import AssetNotFoundError
from src.contexts.asset.presentation.http.v1.assets.controllers import AssetsController
from src.contexts.asset.presentation.http.v1.internal_assets.controllers import (
    InternalAssetsController,
)
from src.setup.ioc.providers import AssetProvider, CoreProvider


def asset_not_found_handler(
    _: Request[object, object, State],
    exc: AssetNotFoundError,
) -> Response[dict[str, str]]:
    """Translate a missing aggregate into a standard HTTP not-found response."""
    return Response(content={"detail": str(exc)}, status_code=HTTP_404_NOT_FOUND)


def create_app() -> Litestar:
    """Compose the HTTP delivery adapter and its Dishka container."""
    app = Litestar(
        route_handlers=[AssetsController, InternalAssetsController],
        exception_handlers={AssetNotFoundError: asset_not_found_handler},
    )
    container = make_async_container(CoreProvider(), AssetProvider())
    setup_dishka(container=container, app=app)
    return app
