"""Provide disposable databases from GitLab services or local Testcontainers."""

import os
from collections.abc import Iterator

import pytest
from testcontainers.community.mongodb import MongoDbContainer
from testcontainers.community.postgres import PostgresContainer


@pytest.fixture(scope="module")
def database_url() -> Iterator[str]:
    """Reuse the PostgreSQL instance dedicated to this job when provided."""
    url = os.getenv("ASSETFLOW_CI_POSTGRES_URL")
    if url is not None:
        yield url
        return
    with PostgresContainer("postgres:17-alpine", driver="asyncpg") as database:
        yield database.get_connection_url()


@pytest.fixture(scope="module")
def mongo_url() -> Iterator[str]:
    """Reuse the MongoDB instance dedicated to this job when provided."""
    url = os.getenv("ASSETFLOW_CI_MONGO_URL")
    if url is not None:
        yield url
        return
    with MongoDbContainer("mongo:8.0") as database:
        yield database.get_connection_url()
