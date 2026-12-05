"""Request and response models for the action and approval routes (C-001).

Entity projections reuse the property names ``docs/Umbra/schema.md`` declares:
an Action and an Approval are returned exactly as the C-001 entity schemas define
them. Optional entity properties are omitted from a response rather than sent as
``null``; a page's ``nextCursor`` is the one nullable field C-001 requires.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_serializer, model_validator

from app.persistence.models.enums import (
    ActionClass,
    ActionStatus,
    ApprovalStatus,
    RiskLevel,
    TargetService,
)

_NOTE_MAX_LENGTH = 300


class _ResponseModel(BaseModel):
    """A response projection that drops unset optional entity properties."""

    model_config = ConfigDict(extra="forbid")

    @model_serializer(mode="wrap")
    def _drop_unset(self, handler: object) -> object:
        data = handler(self)  # type: ignore[operator]
        if isinstance(data, dict):
            return {key: value for key, value in data.items() if value is not None}
        return data


class ActionModel(_ResponseModel):
    """One Action entity (C-001, Screen 16)."""

    id: str
    threadId: str
    actorShadowId: str
    ownerUserId: str
    category: ActionClass
    targetService: TargetService
    description: str
    riskLevel: RiskLevel
    status: ActionStatus
    reversible: bool
    costCents: int
    externalReference: str | None = None
    createdAt: datetime
    executedAt: datetime | None = None


class ApprovalModel(_ResponseModel):
    """One Approval entity (C-001, Screens 6 and 8)."""

    id: str
    actionId: str
    ownerUserId: str
    status: ApprovalStatus
    note: str | None = None
    createdAt: datetime
    expiresAt: datetime
    decidedAt: datetime | None = None


class ApprovalListItem(_ResponseModel):
    """One approval with the proposed action the sheet renders (C-001 rev 6).

    The list does not project the action before an edit; the decision response
    carries ``previousAction`` at decision time, and durable previous-version
    history lands with the FEAT-008 action log.
    """

    approval: ApprovalModel
    action: ActionModel


class ApprovalDecision(_ResponseModel):
    """The recorded decision, its action, and the action before an edit (C-001)."""

    approval: ApprovalModel
    action: ActionModel
    previousAction: ActionModel | None = None


class ActionPage(BaseModel):
    """Cursor page of the owner's actions, newest first (C-001, Screen 15)."""

    model_config = ConfigDict(extra="forbid")

    items: list[ActionModel]
    nextCursor: str | None


class ApprovalPage(BaseModel):
    """Cursor page of approvals with their actions, newest first (C-001)."""

    model_config = ConfigDict(extra="forbid")

    items: list[ApprovalListItem]
    nextCursor: str | None


class ApprovalActionEdits(BaseModel):
    """The Action parameters an approved decision may change (C-001, FEAT-007 AC3).

    ``description`` carries the plan text, including the time, place, and
    recipient, so it is how the owner changes the time; ``costCents`` is the
    amount. Every other Action property is server-owned. At least one parameter
    is required, and the contract validates the values against the Action schema.
    """

    model_config = ConfigDict(extra="forbid")

    description: str | None = Field(default=None, max_length=500)
    costCents: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _requires_an_editable_parameter(self) -> ApprovalActionEdits:
        if self.description is None and self.costCents is None:
            raise ValueError("An edit must change description or costCents.")
        return self


class DecideApprovalRequest(BaseModel):
    """Body of ``decideApproval``; only a final owner decision is accepted."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["approved", "denied"]
    note: str | None = Field(default=None, max_length=_NOTE_MAX_LENGTH)
    edits: ApprovalActionEdits | None = None

    @model_validator(mode="after")
    def _edits_only_accompany_approval(self) -> DecideApprovalRequest:
        if self.edits is not None and self.status == "denied":
            raise ValueError("A denied decision cannot carry edits.")
        return self


__all__ = [
    "ActionModel",
    "ActionPage",
    "ApprovalActionEdits",
    "ApprovalDecision",
    "ApprovalListItem",
    "ApprovalModel",
    "ApprovalPage",
    "DecideApprovalRequest",
]
