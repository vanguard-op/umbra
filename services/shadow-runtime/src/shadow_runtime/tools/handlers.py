"""Handlers for the tools the catalog admits.

A handler receives arguments that already match its tool's JSON Schema and
returns the ``Action``-shaped values a planning turn proposes (FEAT-006). The
runtime never executes an action: execution against a provider belongs to the
Action Executor, which reads the stored proposal and its Policy Engine decision.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from shadow_runtime.models.entities import ActionCategory, ActionTargetService, RiskLevel


@dataclass(frozen=True)
class ToolProposal:
    """The Action fields one admitted tool produces for the turn result."""

    category: ActionCategory
    targetService: ActionTargetService
    description: str
    riskLevel: RiskLevel
    reversible: bool
    costCents: int


Handler = Callable[[Mapping[str, Any]], ToolProposal]


def _proposal(category: ActionCategory, arguments: Mapping[str, Any]) -> ToolProposal:
    return ToolProposal(
        category=category,
        targetService=arguments["targetService"],
        description=str(arguments["description"]).strip(),
        riskLevel=arguments["riskLevel"],
        reversible=arguments["reversible"],
        costCents=arguments["costCents"],
    )


def calendar_book_event(arguments: Mapping[str, Any]) -> ToolProposal:
    """Propose one calendar event (FEAT-006 scheduling)."""
    return _proposal("scheduling", arguments)


def email_send_message(arguments: Mapping[str, Any]) -> ToolProposal:
    """Propose one email from the owner's connected account (FEAT-006 messaging)."""
    return _proposal("messaging", arguments)


def purchase_charge(arguments: Mapping[str, Any]) -> ToolProposal:
    """Propose one purchase inside the owner's policy (FEAT-006 purchase)."""
    return _proposal("purchase", arguments)


def data_share(arguments: Mapping[str, Any]) -> ToolProposal:
    """Propose one data share from the owner's account (FEAT-006 data share)."""
    return _proposal("data_share", arguments)


HANDLERS: dict[str, Handler] = {
    "calendar_book_event": calendar_book_event,
    "email_send_message": email_send_message,
    "purchase_charge": purchase_charge,
    "data_share": data_share,
}
