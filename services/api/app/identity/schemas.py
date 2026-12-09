"""Request and response models for the identity surface (C-001).

Every request model rejects unknown fields and binds its camelCase wire names to
snake_case Python attributes. Response models are built from the ORM rows and the
projections the contract declares for ``User``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    field_validator,
    model_validator,
)
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import UserLocale, UserRole, UserStatus

# C-001 revision 2: User.photoUrl is the authenticated read path, never the
# object key, so the key the account stores stays server-side (NFR-038).
PHOTO_READ_PATH = "/v1/users/me/photo"

EmailAddress = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]

DisplayName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=80),
]


def _validate_iana_time_zone(value: str) -> str:
    """Reject an identifier the IANA database does not resolve (C-001 revision 3)."""
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("timeZone must be a valid IANA time zone identifier.") from exc
    return value


# The wire pattern from User.timeZone, then a lookup so a syntactically valid
# but unknown key such as ``Mars/Olympus`` is rejected at the boundary.
TimeZone = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z][A-Za-z0-9_+-]*(/[A-Za-z0-9_+-]+)*$",
    ),
    AfterValidator(_validate_iana_time_zone),
]


class WireModel(BaseModel):
    """Base for wire models: camelCase aliases, strict unknown-field rejection."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class ReadModel(BaseModel):
    """Base for response models projected from ORM rows."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class UserRead(ReadModel):
    """The full ``User`` projection C-001 returns for the signed-in owner."""

    id: str
    display_name: str
    email: str
    photo_url: str | None = None
    locale: UserLocale
    time_zone: str
    role: UserRole
    age_attested_at: datetime | None = None
    status: UserStatus
    # C-001 revision 20: owner-only, set when deletion is requested; absent when
    # no deletion is pending (FEAT-001, FEAT-015, NFR-031).
    deletion_scheduled_for: datetime | None = None
    created_at: datetime

    @field_serializer("photo_url")
    def _serialize_photo_url(self, value: str | None) -> str | None:
        """Project the stored object key to the authenticated read path."""
        return PHOTO_READ_PATH if value is not None else None


class AgeAttestationRequest(WireModel):
    is_adult: bool


class AgeAttestation(ReadModel):
    attestation_token: str
    expires_at: datetime


class RegistrationOptionsRequest(WireModel):
    email: EmailAddress


class SignInOptionsRequest(WireModel):
    email: EmailAddress


class AuthChallenge(ReadModel):
    challenge_id: str
    public_key: dict
    expires_at: datetime


class RegistrationRequest(WireModel):
    email: EmailAddress
    time_zone: TimeZone | None = None
    # C-001 revision 4: a registration without a token starts pending and the
    # owner records the attestation from Age Attestation (FEAT-001 path C).
    attestation_token: str | None = Field(default=None, min_length=1, max_length=512)
    challenge_id: str = Field(min_length=1, max_length=512)
    credential: dict


class SessionRequest(WireModel):
    challenge_id: str = Field(min_length=1, max_length=512)
    credential: dict


class EmailCodeRequest(WireModel):
    email: EmailAddress
    purpose: Literal["sign_in", "registration"]


class EmailCodeSessionRequest(WireModel):
    email: EmailAddress
    code: str = Field(min_length=1, max_length=32)
    attestation_token: str | None = Field(default=None, max_length=512)


class RefreshRequest(WireModel):
    refresh_token: str = Field(min_length=1, max_length=512)


class Session(ReadModel):
    access_token: str
    refresh_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int = Field(ge=1)
    user: UserRead


class PasskeyCredentialView(ReadModel):
    """One registered passkey as its owner sees it (C-001 revision 4).

    The WebAuthn credential id, public key, and signature counter are deliberately
    absent: the device list carries only what NFR-019 lets the owner see.
    """

    id: str
    transports: str
    created_at: datetime
    last_used_at: datetime


class PasskeyCredentialPage(ReadModel):
    """Cursor page of the owner's registered passkeys."""

    items: list[PasskeyCredentialView]
    next_cursor: str | None


class UpdateCurrentUserRequest(WireModel):
    display_name: DisplayName | None = None
    locale: UserLocale | None = None
    time_zone: TimeZone | None = None

    @field_validator("display_name")
    @classmethod
    def _reject_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("displayName must not be blank")
        return value

    @model_validator(mode="after")
    def _require_a_field(self) -> UpdateCurrentUserRequest:
        if self.display_name is None and self.locale is None and self.time_zone is None:
            raise ValueError(
                "At least one of displayName, locale, or timeZone is required."
            )
        return self
