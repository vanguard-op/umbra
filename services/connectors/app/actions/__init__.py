"""The connector's execution surface: checks, reservations, and typed outcomes.

``ActionExecutor`` is the only path from an Action to a provider call; the
models mirror C-006 and the idempotency store keeps the reservation in Redis
(services/connectors/AGENTS.md).
"""

from app.actions.executor import ActionExecutor

__all__ = ["ActionExecutor"]