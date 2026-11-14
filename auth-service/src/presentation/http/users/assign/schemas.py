"""Explicit user role assignment input."""

from pydantic import BaseModel, ConfigDict, Field


class AssignmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    roles: list[str] = Field(max_length=32)
