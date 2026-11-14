"""Issue a browser CSRF token before authentication."""

import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Response

from src.presentation.http.dependencies import runtime
from src.setup.runtime import Runtime

router = APIRouter()


@router.get("/session/csrf")
async def issue_csrf(
    response: Response, app: Annotated[Runtime, Depends(runtime)]
) -> dict[str, str]:
    token = secrets.token_urlsafe(32)
    response.set_cookie(
        "af_csrf",
        token,
        secure=app.settings.secure_cookies,
        samesite="strict",
        path="/",
        max_age=3_600,
    )
    response.headers["Cache-Control"] = "no-store"
    return {"csrf_token": token}
