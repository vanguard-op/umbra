"""Wire models for the admin safety slice (C-002; FEAT-011, FEAT-014).

Request models reject unknown fields before domain logic. Response models reuse
the entity projections the owning modules publish so a case projection carries
the exact ``Report``, ``Thread``, ``ThreadParticipant``, ``Message``, ``Action``,
``Friendship``, and ``Shadow`` shapes ``docs/Umbra/schema.md`` defines, never a
second copy of an entity.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.actions.schemas import ActionModel
from app.audit.schemas import AuditEventRead
from app.conversations.schemas import (
    MessageHoldModel,
    MessageModel,
    ShadowModel,
    ThreadModel,
    ThreadParticipantModel,
)
from app.friends.schemas import FriendshipModel
from app.identity.schemas import EmailAddress, ReadModel, WireModel
from app.persistence.models.enums import (
    ReportCategory,
    ReportStatus,
    UserStatus,
)
from app.safety.schemas import ReportRead

ReasonText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
]
ResolutionStatus = Literal["resolved", "dismissed"]
HoldDecisionStatus = Literal["cleared", "blocked"]


class AdminChallengeRequest(WireModel):
    """Body of ``createAdminAuthChallenge`` (C-002, Screen 19)."""

    email: EmailAddress


class AdminChallenge(ReadModel):
    """The staff challenge envelope (C-002; NFR-013).

    The response is identical whether or not the address belongs to a staff
    account, so the surface does not reveal account existence.
    """

    challenge_id: str
    expires_at: datetime


class AdminSessionRequest(WireModel):
    """Body of ``createAdminSession`` (C-002, Screen 19)."""

    challenge_id: str
    code: str = Field(min_length=1)


class AdminReportResolutionRequest(WireModel):
    """Body of ``resolveAdminReport`` (C-002, Screen 21).

    Only ``resolved`` and ``dismissed`` close a case; the other Report states are
    refused at the boundary.
    """

    status: ResolutionStatus
    reason: ReasonText


class AdminHoldDecisionRequest(WireModel):
    """Body of ``decideHold`` (C-002 revision 1, Screen 21).

    A hold is decided once: ``held`` is the review state being left behind, so
    only ``cleared`` and ``blocked`` are accepted at the boundary.
    """

    status: HoldDecisionStatus
    reason: ReasonText


class AdminUserView(ReadModel):
    """Staff-facing User projection for a case account panel (C-002).

    The email is deliberately absent from the admin projection.
    """

    id: str
    display_name: str
    status: UserStatus


class AdminReportQueueQuery(WireModel):
    """Filters and cursor for the case queue (C-002, Screen 20).

    The queue orders every case oldest first and never pages past a row that
    arrived between two requests.
    """

    cursor: str | None = Field(default=None, max_length=512)
    limit: int = Field(default=50, ge=1, le=100)
    status: ReportStatus | None = None
    category: ReportCategory | None = None


class AdminActionRequest(WireModel):
    """Body of a suspension or warning (C-002, Screen 21).

    The reason is required: an enforcement action without one is rejected at the
    boundary before the audit entry or the effect is attempted.
    """

    reason: ReasonText


class AdminMetrics(ReadModel):
    """Read-only dashboard counts (C-002, Screen 20).

    Every value is an aggregate the service computes; none is a stored entity.
    """

    open_reports: int = Field(ge=0)
    safety_holds: int = Field(ge=0)
    failed_actions: int = Field(ge=0)
    generated_at: datetime


class AuditExport(ReadModel):
    """The filtered audit range as a JSON export (C-002, Screen 22).

    ``truncated`` is true when the range exceeds the 10,000-row export cap.
    """

    items: list[AuditEventRead]
    truncated: bool
    generated_at: datetime


class AdminCaseDetail(ReadModel):
    """One case assembled from the entities Screen 21 reads on one screen.

    ``hold`` is projected when ``Report.holdId`` names a MessageHold. A case
    whose reporter account was deleted carries ``reporterAccountDeleted`` and no
    ``reporter``, so the transcript never exposes a deleted identity (C-002,
    NFR-036).
    """

    report: ReportRead
    hold: MessageHoldModel | None = None
    thread: ThreadModel | None = None
    participants: list[ThreadParticipantModel]
    messages: list[MessageModel]
    actions: list[ActionModel]
    friendship: FriendshipModel | None = None
    reporter: AdminUserView | None = None
    reporter_account_deleted: bool
    owner: AdminUserView | None = None
    shadow: ShadowModel | None = None


__all__ = [
    "AdminActionRequest",
    "AdminCaseDetail",
    "AdminChallenge",
    "AdminChallengeRequest",
    "AdminHoldDecisionRequest",
    "AdminMetrics",
    "AdminReportQueueQuery",
    "AdminReportResolutionRequest",
    "AdminSessionRequest",
    "AdminUserView",
    "AuditExport",
    "HoldDecisionStatus",
    "ReasonText",
    "ResolutionStatus",
]
