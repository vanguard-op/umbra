"""Composition for the action and approval routes.

The service owns the transaction; the router asks the application for the
process-wide database and builds one service around it. A test substitutes the
service dependency to inject its own clock and policy evaluator.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.actions.service import ActionService
from app.gateway.dependencies import get_database
from app.persistence.database import Database


def get_action_service(
    database: Annotated[Database, Depends(get_database)],
) -> ActionService:
    """Build the module service around the process database."""
    return ActionService(database=database)


ActionServiceDep = Annotated[ActionService, Depends(get_action_service)]

__all__ = ["ActionServiceDep", "get_action_service"]
