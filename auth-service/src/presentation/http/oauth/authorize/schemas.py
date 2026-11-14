"""Authorization request bound to PKCE S256."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AuthorizationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    client_id: str = Field(max_length=128)
    redirect_uri: str = Field(max_length=2_048)
    code_challenge: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$")
    state: str = Field(min_length=16, max_length=256)
    response_type: Literal["code"] = "code"
    code_challenge_method: Literal["S256"] = "S256"
