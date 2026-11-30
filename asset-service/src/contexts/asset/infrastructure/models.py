"""Register all ORM mappings for migration metadata discovery."""

from src.contexts.asset.infrastructure.base import Base
from src.contexts.asset.infrastructure.metadata.model import MetadataRecord
from src.contexts.asset.infrastructure.outbox.model import OutboxRecord
from src.contexts.asset.infrastructure.persistence import AssetModel
from src.contexts.asset.infrastructure.search.model import SearchRecord
from src.contexts.asset.infrastructure.versions.model import VersionRecord
from src.contexts.collaboration.infrastructure.activity.model import ActivityRecord
from src.contexts.collaboration.infrastructure.models import (
    BindingRecord,
    CollectionRecord,
    InvitationRecord,
    MemberRecord,
    WorkspaceRecord,
)

__all__ = [
    "ActivityRecord",
    "AssetModel",
    "Base",
    "BindingRecord",
    "CollectionRecord",
    "InvitationRecord",
    "MemberRecord",
    "MetadataRecord",
    "OutboxRecord",
    "SearchRecord",
    "VersionRecord",
    "WorkspaceRecord",
]
