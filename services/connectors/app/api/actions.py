"""Execution, undo, and authentication routes (C-006, FEAT-006, NFR-040).

Neither route calls a provider directly: both go through ``ActionExecutor``, the
only path from an Action to a provider call. The executor is built from the
resources the process lifespan creates, so the routes add no state of their own.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request

from app.actions.executor import ActionExecutor
from app.actions.models import (
    AuthenticationHandoff,
    AuthenticationRequest,
    ExecutionRequest,
    ExecutionResult,
    UndoRequest,
    UndoResult,
)

router = APIRouter(tags=["Execution"])


def get_executor(request: Request) -> ActionExecutor:
    """Return the process executor, composing it from state on first use."""
    state = request.app.state
    executor = getattr(state, "action_executor", None)
    if executor is None:
        executor = ActionExecutor(
            connections=state.connections,
            vault=state.vault,
            registry=state.registry,
            redis=state.redis,
        )
        state.action_executor = executor
    return executor


ExecutorDep = Annotated[ActionExecutor, Depends(get_executor)]


@router.post(
    "/internal/v1/executions",
    response_model=ExecutionResult,
    response_model_exclude_none=True,
    operation_id="executeAction",
)
async def execute_action(
    payload: ExecutionRequest,
    executor: ExecutorDep,
) -> ExecutionResult:
    """Execute an approved action at its provider, once per idempotency key."""
    return await executor.execute(payload)


@router.post(
    "/internal/v1/executions/{actionId}/undo",
    response_model=UndoResult,
    response_model_exclude_none=True,
    operation_id="undoAction",
)
async def undo_action(
    action_id: Annotated[str, Path(alias="actionId", min_length=1)],
    payload: UndoRequest,
    executor: ExecutorDep,
) -> UndoResult:
    """Undo an executed action through the adapter's reversal capability."""
    return await executor.undo(action_id, payload)


@router.post(
    "/internal/v1/executions/{actionId}/authentication",
    response_model=AuthenticationHandoff,
    response_model_exclude_none=True,
    operation_id="createAuthenticationHandoff",
)
async def create_authentication_handoff(
    action_id: Annotated[str, Path(alias="actionId", min_length=1)],
    payload: AuthenticationRequest,
    executor: ExecutorDep,
) -> AuthenticationHandoff:
    """Return the provider-hosted step for a challenged purchase."""
    return await executor.authentication_handoff(action_id, payload)


__all__ = ["get_executor", "router"]