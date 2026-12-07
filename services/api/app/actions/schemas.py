"""Request and response models for the action and approval routes (C-001).

Entity projections reuse the property names ``docs/Umbra/schema.md`` declares:
an Action and an Approval are returned exactly as the C-001 entity schemas define
them. Optional entity properties are omitted from a response rather than sent as
``null``; a page's ``nextCursor`` is the one nullable field C-001 requires.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_serializer,
    model_validator,
)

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


class _ParameterModel(BaseModel):
    """The category payload shapes ``docs/Umbra/schema.md`` declares.

    The Action schema selects one of these by category, and its properties are
    the single source of every constraint. The models are also the merge check an
    owner edit runs after applying its partial payload.
    """

    model_config = ConfigDict(extra="forbid")


class MessagingParameters(_ParameterModel):
    recipient: str = Field(max_length=320)
    subject: str = Field(max_length=200)
    body: str = Field(max_length=4000)


class SchedulingParameters(_ParameterModel):
    title: str = Field(max_length=200)
    startsAt: datetime
    endsAt: datetime
    participants: list[str] = Field(min_length=1)
    location: str | None = Field(default=None, max_length=300)


class PurchaseParameters(_ParameterModel):
    merchant: str = Field(max_length=120)
    amountCents: int = Field(ge=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class DataShareParameters(_ParameterModel):
    recipient: str = Field(max_length=320)
    dataDescription: str = Field(max_length=500)
    purpose: str = Field(max_length=300)


_PARAMETER_MODEL: dict[ActionClass, type[_ParameterModel]] = {
    ActionClass.MESSAGING: MessagingParameters,
    ActionClass.SCHEDULING: SchedulingParameters,
    ActionClass.PURCHASE: PurchaseParameters,
    ActionClass.DATA_SHARE: DataShareParameters,
}

# The fields each category carries. An owner edit naming a field outside its
# category is refused instead of being stored in a payload the executor cannot
# use (FEAT-007 edge case: an edit to a parameter the category does not carry).
_PARAMETER_FIELDS: dict[ActionClass, frozenset[str]] = {
    ActionClass.MESSAGING: frozenset({"recipient", "subject", "body"}),
    ActionClass.SCHEDULING: frozenset(
        {"title", "startsAt", "endsAt", "participants", "location"}
    ),
    ActionClass.PURCHASE: frozenset({"merchant", "amountCents", "currency"}),
    ActionClass.DATA_SHARE: frozenset({"recipient", "dataDescription", "purpose"}),
}


def validate_parameters(
    category: ActionClass, parameters: Mapping[str, object]
) -> dict[str, Any]:
    """Validate and normalize one category payload against its Action schema."""
    model = _PARAMETER_MODEL[category]
    return model.model_validate(dict(parameters)).model_dump(mode="json")


def category_parameter_fields(category: ActionClass) -> frozenset[str]:
    """Return the parameter names the Action's category carries."""
    return _PARAMETER_FIELDS[category]


class ActionVersionModel(BaseModel):
    """One immutable Action plan snapshot (C-001 revision 11, FEAT-008)."""

    model_config = ConfigDict(extra="forbid")

    versionNumber: int = Field(ge=1)
    source: Literal["proposed", "approved"]
    description: str
    parameters: dict[str, Any]
    costCents: int
    createdAt: datetime


class ActionModel(_ResponseModel):
    """One Action entity (C-001, Screens 15 and 16)."""

    id: str
    threadId: str
    actorShadowId: str
    ownerUserId: str
    category: ActionClass
    targetService: TargetService
    description: str
    # The owner and approval responses always project these. They stay optional
    # because the admin case projection (C-002) has not been revised to pass them
    # yet; its typed response omits them instead of failing validation.
    parameters: dict[str, Any] | None = None
    riskLevel: RiskLevel
    status: ActionStatus
    reversible: bool
    costCents: int
    externalReference: str | None = None
    # The plain-language reason a failed action shows on Action Detail. Present
    # only while the status is failed, so every other projection omits it
    # (schema.md, C-001 revision 12, Screen 16). Existing rows predate it.
    failureReason: str | None = Field(default=None, max_length=300)
    versions: list[ActionVersionModel] | None = Field(
        default=None, min_length=1, max_length=2
    )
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
    """The recorded decision and its action, carrying both versions on an edit.

    Revision 11 withdraws the transport-only ``previousAction``: the proposed
    version is durable in ``Action.versions``, and the action carries the values
    currently in force (C-001 revision 11, FEAT-008).
    """

    approval: ApprovalModel
    action: ActionModel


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


class ActionAuthentication(BaseModel):
    """The transport-only Stripe-hosted step for a challenged purchase (C-001).

    The URL is a capability secret: the client opens it in the system browser,
    completes or abandons the step at Stripe, and never receives card data. No
    charge is confirmed by this response, and the URL is never logged, stored, or
    placed in Action.externalReference (NFR-040).
    """

    model_config = ConfigDict(extra="forbid")

    authenticationUrl: str = Field(min_length=1, max_length=2048)
    expiresAt: datetime

    @field_validator("authenticationUrl")
    @classmethod
    def _is_an_https_capability(cls, value: str) -> str:
        if not value.startswith("https://"):
            raise ValueError("An authentication handoff must be an HTTPS URL.")
        return value


class ApprovalParameterEdits(BaseModel):
    """The category fields an approved decision may change (C-001 revision 11).

    Each property references the Action schema's own field, so the constraints
    are not retyped. A supplied field replaces its proposed value; every
    unmentioned field keeps its proposed value. The service rejects a field the
    Action's category does not carry before merging.
    """

    model_config = ConfigDict(extra="forbid")

    recipient: str | None = Field(default=None, max_length=320)
    subject: str | None = Field(default=None, max_length=200)
    body: str | None = Field(default=None, max_length=4000)
    title: str | None = Field(default=None, max_length=200)
    startsAt: datetime | None = None
    endsAt: datetime | None = None
    participants: list[str] | None = Field(default=None, min_length=1)
    location: str | None = Field(default=None, max_length=300)
    merchant: str | None = Field(default=None, max_length=120)
    amountCents: int | None = Field(default=None, ge=1)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    dataDescription: str | None = Field(default=None, max_length=500)
    purpose: str | None = Field(default=None, max_length=300)

    @model_validator(mode="before")
    @classmethod
    def _rejects_explicit_null(cls, data: object) -> object:
        if isinstance(data, dict) and any(value is None for value in data.values()):
            raise ValueError("An edited parameter cannot be null.")
        return data

    @model_validator(mode="after")
    def _requires_a_parameter(self) -> ApprovalParameterEdits:
        if not self.model_fields_set:
            raise ValueError("An edit must change at least one parameter.")
        return self


class ApprovalActionEdits(BaseModel):
    """The Action plan an approved decision may change (C-001, FEAT-007 AC3).

    ``description`` carries the plan text; ``parameters`` carries only the fields of
    the Action's category that the owner changes. Every other Action property is
    server-owned. At least one of the two is required.
    """

    model_config = ConfigDict(extra="forbid")

    description: str | None = Field(default=None, max_length=500)
    parameters: ApprovalParameterEdits | None = None

    @model_validator(mode="before")
    @classmethod
    def _rejects_explicit_null(cls, data: object) -> object:
        if isinstance(data, dict) and any(value is None for value in data.values()):
            raise ValueError("An edit cannot set description or parameters to null.")
        return data

    @model_validator(mode="after")
    def _requires_an_editable_parameter(self) -> ApprovalActionEdits:
        if self.description is None and self.parameters is None:
            raise ValueError("An edit must change description or parameters.")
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
    "ActionAuthentication",
    "ActionModel",
    "ActionPage",
    "ActionVersionModel",
    "ApprovalActionEdits",
    "ApprovalDecision",
    "ApprovalListItem",
    "ApprovalModel",
    "ApprovalPage",
    "ApprovalParameterEdits",
    "DataShareParameters",
    "DecideApprovalRequest",
    "MessagingParameters",
    "PurchaseParameters",
    "SchedulingParameters",
    "category_parameter_fields",
    "validate_parameters",
]
