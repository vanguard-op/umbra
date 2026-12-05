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
from app.conversations.schemas import (
    MessageModel,
    ShadowModel,
    ThreadModel,
    ThreadParticipantModel,
)
from app.friends.schemas import FriendshipModel
from app.identity.schemas import EmailAddress, ReadModel, WireModel
from app.persistence.models.enums import UserStatus
from app.safety.schemas import ReportRead

ReasonText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
]
ResolutionStatus = Literal["resolved", "dismissed"]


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


class AdminActionRequest(WireModel):
    """Body of ``clearReportHold`` (C-002, Screen 21)."""

    reason: ReasonText


class AdminUserView(ReadModel):
    """Staff-facing User projection for a case account panel (C-002).

    The email is deliberately absent from the admin projection.
    """

    id: str
    display_name: str
    status: UserStatus


class AdminCaseDetail(ReadModel):
    """One case assembled from the entities Screen 21 reads on one screen."""

    report: ReportRead
    thread: ThreadModel | None = None
    participants: list[ThreadParticipantModel]
    messages: list[MessageModel]
    actions: list[ActionModel]
    friendship: FriendshipModel | None = None
    reporter: AdminUserView
    owner: AdminUserView | None = None
    shadow: ShadowModel | None = None


__all__ = [
    "AdminActionRequest",
    "AdminCaseDetail",
    "AdminChallenge",
    "AdminChallengeRequest",
    "AdminReportResolutionRequest",
    "AdminSessionRequest",
    "AdminUserView",
    "ReasonText",
    "ResolutionStatus",
]
