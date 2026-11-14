"""Custom role input."""

from pydantic import BaseModel, ConfigDict, Field


class RoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    permissions: set[str] = Field(max_length=32)
