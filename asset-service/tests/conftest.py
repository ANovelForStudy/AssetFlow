"""Classify suites consistently without coupling tests to directory imports."""

import pytest


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Apply suite markers from each test's location."""
    for item in items:
        for suite in ("unit", "integration", "e2e"):
            if suite in item.path.parts:
                item.add_marker(getattr(pytest.mark, suite))
