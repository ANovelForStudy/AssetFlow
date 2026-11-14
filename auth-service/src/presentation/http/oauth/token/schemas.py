"""OAuth token endpoint response."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grant_type: Literal["authorization_code", "refresh_token"]
    client_id: str = Field(max_length=128)
    code: str = Field(default="", max_length=128, pattern=r"^[A-Za-z0-9_-]*$")
    redirect_uri: str = Field(default="", max_length=2_048)
    code_verifier: str = Field(default="", max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int = 300
