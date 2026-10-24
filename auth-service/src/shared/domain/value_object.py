from abc import ABC, abstractmethod
from dataclasses import dataclass

from loguru import logger

from src.shared.domain.error import DomainError


@dataclass(
    eq=True,
    kw_only=True,
    frozen=True,
)
class ValueObject(ABC):
    def __post_init__(self) -> None:
        try:
            self._validate()
        except DomainError:
            logger.debug(f"{type(self).__name__} rejected the value it was given")
            raise

    @abstractmethod
    def _validate(self) -> None: ...
