"""Errors with distinct retry semantics for processing tasks."""


class UnsupportedAssetError(Exception):
    """Raised for an asset type that this worker intentionally does not support."""


class AssetRemovedError(Exception):
    """The asset was deleted while processing was in flight."""


class OriginalMissingError(Exception):
    """The original no longer exists in binary storage."""
