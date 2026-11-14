"""Stable public errors without leaking implementation details."""

from fastapi import Request
from fastapi.responses import JSONResponse

from src.contexts.identity.application.errors import (
    AuthenticationError,
    RegistrationError,
)
from src.contexts.oauth.domain.errors import InvalidGrantError


def authentication_error(_: Request, error: Exception) -> JSONResponse:
    if isinstance(error, AuthenticationError):
        return JSONResponse(
            {"detail": "Authentication required"},
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
        )
    if isinstance(error, InvalidGrantError):
        return JSONResponse({"error": "invalid_grant"}, status_code=400)
    if isinstance(error, RegistrationError):
        return JSONResponse(
            {"detail": "Registration could not be completed"}, status_code=409
        )
    if isinstance(error, PermissionError):
        return JSONResponse({"detail": "Permission denied"}, status_code=403)
    return JSONResponse({"detail": "Invalid request"}, status_code=400)
