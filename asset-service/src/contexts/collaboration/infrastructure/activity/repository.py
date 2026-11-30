"""Append and page workspace activity using the caller's transaction."""

from uuid import UUID

from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from src.contexts.collaboration.application.activity import ActivityQuery
from src.contexts.collaboration.domain.activity import Action, Activity
from src.contexts.collaboration.domain.roles import Role
from src.contexts.collaboration.infrastructure.activity.model import ActivityRecord


class SQLActivity:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def append(self, entry: Activity) -> None:
        """Stage a row without committing the caller's transaction."""
        self._session.add(
            ActivityRecord(
                id=entry.id,
                workspace_id=entry.workspace_id,
                occurred_at=entry.occurred_at,
                actor_id=entry.actor_id,
                actor_name=entry.actor_name,
                action=entry.action.value,
                resource_id=entry.resource_id,
                resource_label=entry.resource_label,
                previous_role=entry.previous_role,
                new_role=entry.new_role,
            )
        )

    async def page(self, workspace_id: UUID, query: ActivityQuery) -> list[Activity]:
        """Read one extra row to detect whether a subsequent page exists."""
        statement = select(ActivityRecord).where(
            ActivityRecord.workspace_id == workspace_id
        )
        if query.before is not None:
            cursor = await self._session.scalar(
                statement.where(ActivityRecord.id == query.before)
            )
            if cursor is None:
                raise ValueError("Invalid activity cursor")
            statement = statement.where(
                tuple_(ActivityRecord.occurred_at, ActivityRecord.id)
                < tuple_(cursor.occurred_at, cursor.id)
            )
        if query.actor_id is not None:
            statement = statement.where(ActivityRecord.actor_id == query.actor_id)
        if query.action is not None:
            statement = statement.where(ActivityRecord.action == query.action.value)
        rows = await self._session.scalars(
            statement.order_by(
                ActivityRecord.occurred_at.desc(), ActivityRecord.id.desc()
            ).limit(query.limit + 1)
        )
        return [
            Activity(
                id=row.id,
                workspace_id=row.workspace_id,
                occurred_at=row.occurred_at,
                actor_id=row.actor_id,
                actor_name=row.actor_name,
                action=Action(row.action),
                resource_id=row.resource_id,
                resource_label=row.resource_label,
                previous_role=Role(row.previous_role)
                if row.previous_role is not None
                else None,
                new_role=Role(row.new_role) if row.new_role is not None else None,
            )
            for row in rows
        ]
