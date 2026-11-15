"""Register all ORM mappings for migration metadata discovery."""

from src.contexts.asset.infrastructure.base import Base
from src.contexts.asset.infrastructure.metadata.model import MetadataRecord
from src.contexts.asset.infrastructure.outbox.model import OutboxRecord
from src.contexts.asset.infrastructure.persistence import AssetModel
from src.contexts.asset.infrastructure.search.model import SearchRecord

__all__ = ["AssetModel", "Base", "MetadataRecord", "OutboxRecord", "SearchRecord"]
