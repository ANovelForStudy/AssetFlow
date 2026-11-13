"""Base class for immutable, self-validating value objects."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class ValueObject(ABC):
    """Immutable value object with validation at construction time."""

    def __post_init__(self) -> None:
        """Validate the object's invariant after dataclass initialization."""
        self._validate()

    @abstractmethod
    def _validate(self) -> None:
        """Raise a domain error when the value violates its invariant."""
