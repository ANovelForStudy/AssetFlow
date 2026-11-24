"""Authentication against live auth-service state, including revoked sessions."""

from typing import TYPE_CHECKING, cast
from uuid import UUID

from litestar.exceptions import NotAuthorizedException
from litestar.status_codes import HTTP_200_OK
from pydantic import BaseModel, ConfigDict

from src.contexts.asset.application.access import Actor
from src.infrastructure.telemetry import carrier

if TYPE_CHECKING:
    from litestar import Request
    from litestar.connection import ASGIConnection
    from litestar.datastructures import State
    from litestar.handlers.base import BaseRouteHandler


class IdentityResponse(BaseModel):
    """Validate the auth-service response at the service boundary."""

    model_config = ConfigDict(extra="ignore")
    id: UUID
    permissions: frozenset[str]
    username: str


async def authenticate(
    request: "ASGIConnection[BaseRouteHandler, object, object, State]",
    _: "BaseRouteHandler",
) -> None:
    """Ask the issuer to verify JWT and live permissions, failing closed."""
    authorization = request.headers.get("authorization", "")
    if not authorization.startswith("Bearer "):
        raise NotAuthorizedException("Bearer token required")
    response = await request.app.state.auth_client.get(
        "/session/me",
        headers={"Authorization": authorization, **carrier()},
    )
    if response.status_code != HTTP_200_OK:
        raise NotAuthorizedException("Invalid or revoked access token")
    subject = IdentityResponse.model_validate_json(response.content)
    request.scope["user"] = Actor(subject.id, subject.permissions, subject.username)


def actor(request: "Request[object, object, State]") -> Actor:
    """Read the validated principal established by the authentication guard."""
    return cast("Actor", request.scope["user"])
