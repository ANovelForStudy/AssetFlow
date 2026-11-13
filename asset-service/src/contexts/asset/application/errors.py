"""Application-level errors for asset interactors."""


class AssetNotFoundError(Exception):
    """Raised when an asset requested by an interactor does not exist."""
