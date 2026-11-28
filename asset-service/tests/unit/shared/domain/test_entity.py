from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import allure
import pytest

from src.shared.domain.entity import Entity
from src.shared.domain.error import DomainError, InconsistentTimeError

pytestmark = [
    allure.epic("Domain Foundations"),
    allure.feature("Domain Entities and Events"),
]


@dataclass(eq=False, kw_only=True)
class ExampleEntity(Entity[UUID]):
    name: str


def test_entities_with_same_identity_are_equal() -> None:
    entity_id = UUID("bc6fcd54-cc8c-4d66-b667-0de35b78e646")

    first = ExampleEntity(id=entity_id, name="first")
    second = ExampleEntity(id=entity_id, name="second")

    assert first == second


def test_entity_identity_cannot_change() -> None:
    entity = ExampleEntity(id=UUID("bc6fcd54-cc8c-4d66-b667-0de35b78e646"), name="asset")

    with pytest.raises(DomainError, match="Changing an entity ID"):
        entity.id = UUID("c358f606-9b65-4304-a0ed-0ff0c013f7b3")


def test_entity_rejects_inconsistent_timestamps() -> None:
    created_at = datetime(2026, 1, 1, tzinfo=UTC)

    with pytest.raises(InconsistentTimeError):
        ExampleEntity(
            id=UUID("bc6fcd54-cc8c-4d66-b667-0de35b78e646"),
            name="asset",
            created_at=created_at,
            updated_at=created_at - timedelta(seconds=1),
        )
