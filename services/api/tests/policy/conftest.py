"""Policy test fixtures."""

from __future__ import annotations

import pytest

from tests.policy.helpers import InMemoryPolicyStore


@pytest.fixture
def store() -> InMemoryPolicyStore:
    return InMemoryPolicyStore()
