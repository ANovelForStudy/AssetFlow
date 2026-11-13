"""Errors with distinct retry semantics for processing tasks."""


class UnsupportedAssetError(Exception):
    """Raised for an asset type that this worker intentionally does not support."""
