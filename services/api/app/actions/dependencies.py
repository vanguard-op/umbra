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

from app.actions.execution import ActionExecutionService
from app.actions.scope import ConversationThreadPolicyScope
from app.actions.service import ActionService
from app.connections.dependencies import get_connection_service
from app.connections.service import ConnectionService
from app.conversations.dependencies import get_conversation_service
from app.conversations.service import ConversationService
from app.gateway.connector_client import HttpConnectorClient
from app.gateway.dependencies import get_connector_client, get_database
from app.notifications.action_notices import QueuedActionNotifier
from app.notifications.dependencies import NotificationJobQueueDep
from app.persistence.database import Database


def get_thread_policy_scope(
    conversations: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ConversationThreadPolicyScope:
    """Build the thread-scope reader the decision and execution paths re-check with."""
    return ConversationThreadPolicyScope(conversations)


def get_action_notifier(jobs: NotificationJobQueueDep) -> QueuedActionNotifier:
    """Build the owner-notice adapter over the notification worker's queue."""
    return QueuedActionNotifier(jobs)


ActionNotifierDep = Annotated[QueuedActionNotifier, Depends(get_action_notifier)]


def get_action_service(
    database: Annotated[Database, Depends(get_database)],
    thread_scope: Annotated[
        ConversationThreadPolicyScope, Depends(get_thread_policy_scope)
    ],
    notifier: ActionNotifierDep,
) -> ActionService:
    """Build the module service around the process database, scope, and notices."""
    return ActionService(
        database=database, thread_scope=thread_scope, notifier=notifier
    )


def get_action_execution_service(
    database: Annotated[Database, Depends(get_database)],
    thread_scope: Annotated[
        ConversationThreadPolicyScope, Depends(get_thread_policy_scope)
    ],
    connections: Annotated[ConnectionService, Depends(get_connection_service)],
    connector: Annotated[HttpConnectorClient, Depends(get_connector_client)],
    notifier: ActionNotifierDep,
) -> ActionExecutionService:
    """Build the executor around the database, grants, consent, connector, and notices."""
    return ActionExecutionService(
        database=database,
        connector=connector,
        connections=connections,
        thread_scope=thread_scope,
        notifier=notifier,
    )


ActionServiceDep = Annotated[ActionService, Depends(get_action_service)]
ActionExecutionServiceDep = Annotated[
    ActionExecutionService, Depends(get_action_execution_service)
]

__all__ = [
    "ActionExecutionServiceDep",
    "ActionNotifierDep",
    "ActionServiceDep",
    "get_action_execution_service",
    "get_action_notifier",
    "get_action_service",
    "get_thread_policy_scope",
]
