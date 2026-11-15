"""FastAPI composition root; each endpoint owns its HTTP package."""

from fastapi import FastAPI

from src.contexts.identity.application.errors import (
    AuthenticationError,
    RegistrationError,
)
from src.contexts.oauth.domain.errors import InvalidGrantError
from src.presentation.http.errors import authentication_error
from src.presentation.http.health.endpoint import router as health
from src.presentation.http.oauth.authorize.endpoint import router as authorize
from src.presentation.http.oauth.jwks.endpoint import router as jwks
from src.presentation.http.oauth.token.endpoint import router as token
from src.presentation.http.providers.callback.endpoint import router as callback
from src.presentation.http.providers.listing.endpoint import router as providers
from src.presentation.http.providers.start.endpoint import router as start
from src.presentation.http.roles.listing.endpoint import router as roles
from src.presentation.http.roles.save.endpoint import router as save
from src.presentation.http.session.csrf.endpoint import router as csrf
from src.presentation.http.session.login.endpoint import router as login
from src.presentation.http.session.logout.endpoint import router as logout
from src.presentation.http.session.me.endpoint import router as me
from src.presentation.http.session.register.endpoint import router as register
from src.presentation.http.users.assign.endpoint import router as assign
from src.presentation.http.users.listing.endpoint import router as users
from src.presentation.telemetry import TelemetryMiddleware
from src.setup.lifespan import lifespan


def create_app() -> FastAPI:
    app = FastAPI(title="AssetFlow Identity", version="0.1.0", lifespan=lifespan)
    app.add_middleware(TelemetryMiddleware)
    app.include_router(health)
    for provider_router in (providers, start, callback):
        app.include_router(provider_router)
    for router in (
        csrf,
        register,
        login,
        me,
        logout,
        authorize,
        token,
        jwks,
        roles,
        save,
        users,
        assign,
    ):
        app.include_router(router)
    for error in (
        AuthenticationError,
        RegistrationError,
        InvalidGrantError,
        PermissionError,
        ValueError,
    ):
        app.add_exception_handler(error, authentication_error)
    return app
