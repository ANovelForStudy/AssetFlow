"""Request contract for invitations_creation."""

from pydantic import BaseModel, ConfigDict

from src.contexts.collaboration.domain.roles import Role


class Assignment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role | None
