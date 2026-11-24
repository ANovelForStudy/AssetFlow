"""Request contract for invitations_acceptance."""

from pydantic import BaseModel, ConfigDict, Field


class Acceptance(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=40, max_length=64)
