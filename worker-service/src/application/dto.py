"""Versioned task messages received from the processing queue."""

import msgspec


class ProcessAssetMessage(msgspec.Struct, kw_only=True):
    """Contract published by asset-service after metadata is committed."""

    version: int
    asset_id: str
    object_key: str
    content_type: str
    operation: str = "process"
    version_id: str | None = None
