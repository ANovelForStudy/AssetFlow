"""Centralized browser credential cookie policy."""

from fastapi import Response

from src.setup.settings import Settings


def credential(
    response: Response, settings: Settings, name: str, value: str, age: int
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=age,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/api/auth",
    )
