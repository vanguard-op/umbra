"""Composition for the action and approval routes.

The service owns the transaction; the router asks the application for the
process-wide database and builds one service around it. A test substitutes the
service dependency to inject its own clock and policy evaluator.

A decision re-evaluates an approval with the thread's policy scope, so the
service receives the conversation service's thread-context read as a port. This
module asks the conversation module for that read; it never reaches the
conversation or friend-graph tables (services/api/AGENTS.md).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.actions.scope import ConversationThreadPolicyScope, ThreadPolicyScope
from app.actions.service import ActionService
from app.conversations.dependencies import get_conversation_service
from app.conversations.service import ConversationService
from app.gateway.dependencies import get_database
from app.persistence.database import Database


def get_thread_policy_scope(
    conversations: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ThreadPolicyScope:
    """Build the thread-scope reader the decision path re-evaluates with."""
    return ConversationThreadPolicyScope(conversations)


def get_action_service(
    database: Annotated[Database, Depends(get_database)],
    thread_scope: Annotated[ThreadPolicyScope, Depends(get_thread_policy_scope)],
) -> ActionService:
    """Build the module service around the process database and its scope port."""
    return ActionService(database=database, thread_scope=thread_scope)


ActionServiceDep = Annotated[ActionService, Depends(get_action_service)]

__all__ = [
    "ActionServiceDep",
    "get_action_service",
    "get_thread_policy_scope",
]
