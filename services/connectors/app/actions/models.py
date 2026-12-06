"""Request and response models for the C-006 execution boundary.

Entity fields are taken by name from `.contracts/schemas/Action.json` and
`.contracts/schemas/Connection.json`; the request carries the category
parameters the action already holds. Unknown fields are rejected at the
boundary, and a category whose parameters do not match its declared shape is a
typed 422 raised by the executor before any provider call (C-006).
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from pydantic.alias_generators import to_camel

from app.actions.errors import invalid_parameters

ActionCategory = Literal["messaging", "scheduling", "purchase", "data_share"]
TargetService = Literal["email", "calendar", "stripe", "none"]

ExecutionFailureCode = Literal[
    "declined",
    "insufficient_funds",
    "payment_method_expired",
    "authentication_abandoned",
    "authentication_expired",
    "provider_rejected",
    "provider_unavailable",
    "grant_revoked",
    "scope_missing",
    "invalid_parameters",
    "unsupported_action",
]

UndoFailureCode = Literal[
    "not_refundable",
    "refund_rejected",
    "provider_rejected",
    "provider_unavailable",
    "grant_revoked",
    "scope_missing",
    "unsupported_action",
]

# The connected service each category reaches. A purchase is paid through
# Stripe and nothing else; the remaining categories use the owner's email or
# calendar grant, and an action whose target is ``none`` is never sent here
# (C-006, FEAT-006).
CATEGORY_TARGET: dict[str, str] = {
    "messaging": "email",
    "scheduling": "calendar",
    "purchase": "stripe",
    "data_share": "email",
}

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+$")


class _Model(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class MessagingParameters(_Model):
    """Payload for a messaging action (Action.json MessagingParameters)."""

    recipient: str = Field(min_length=1, max_length=320)
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=4000)

    @field_validator("recipient")
    @classmethod
    def _recipient_is_an_address(cls, value: str) -> str:
        if not _EMAIL_PATTERN.match(value):
            raise ValueError("recipient must be an email address")
        return value


class SchedulingParameters(_Model):
    """Payload for a scheduling action (Action.json SchedulingParameters)."""

    title: str = Field(min_length=1, max_length=200)
    starts_at: datetime
    ends_at: datetime
    participants: list[str] = Field(min_length=1)
    location: str | None = Field(default=None, max_length=300)

    @field_validator("starts_at", "ends_at")
    @classmethod
    def _utc(cls, value: datetime) -> datetime:
        return _as_utc(value)

    @field_validator("participants")
    @classmethod
    def _participants_are_addresses(cls, value: list[str]) -> list[str]:
        for participant in value:
            if not _EMAIL_PATTERN.match(participant):
                raise ValueError("every participant must be an email address")
        return value

    @model_validator(mode="after")
    def _end_after_start(self) -> SchedulingParameters:
        if self.ends_at <= self.starts_at:
            raise ValueError("endsAt must be after startsAt")
        return self


class PurchaseParameters(_Model):
    """Payload for a purchase paid through Stripe (Action.json PurchaseParameters)."""

    merchant: str = Field(min_length=1, max_length=120)
    amount_cents: int = Field(ge=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class DataShareParameters(_Model):
    """Payload for a data share action (Action.json DataShareParameters)."""

    recipient: str = Field(min_length=1, max_length=320)
    data_description: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=300)


PARAMETER_MODELS: dict[str, type[BaseModel]] = {
    "messaging": MessagingParameters,
    "scheduling": SchedulingParameters,
    "purchase": PurchaseParameters,
    "data_share": DataShareParameters,
}


def validate_category_target(category: str, target_service: str) -> None:
    """Reject a category whose target service is not the one it reaches."""
    expected = CATEGORY_TARGET.get(category)
    if expected is None or target_service != expected:
        raise invalid_parameters("The action category and its target service do not match.")


class ExecutionRequest(_Model):
    """One approved action to perform at its provider (C-006 ExecutionRequest)."""

    action_id: str = Field(min_length=1)
    owner_user_id: str = Field(min_length=1)
    connection_id: str = Field(min_length=1)
    category: ActionCategory
    target_service: TargetService
    parameters: dict[str, Any]
    idempotency_key: str = Field(min_length=1, max_length=255)

    def validated_parameters(self) -> BaseModel:
        """Return the category's parameter model or raise a typed 422.

        The adapter still receives the parameters exactly as the request carried
        them; this check proves the action names every value its category needs
        before any provider call is made (C-006, FEAT-006).
        """
        validate_category_target(self.category, self.target_service)
        model = PARAMETER_MODELS[self.category]
        try:
            return model.model_validate(self.parameters)
        except ValidationError as exc:
            raise invalid_parameters(
                "The action parameters do not match the action category."
            ) from exc


class UndoRequest(_Model):
    """One reversal of an executed action (C-006 UndoRequest)."""

    connection_id: str = Field(min_length=1)
    category: ActionCategory
    target_service: TargetService
    external_reference: str = Field(min_length=1, max_length=255)
    idempotency_key: str = Field(min_length=1, max_length=255)


class AuthenticationRequest(_Model):
    """The payment whose provider-hosted step is resumed (C-006 AuthenticationRequest)."""

    connection_id: str = Field(min_length=1)
    external_reference: str = Field(min_length=1, max_length=255)


class AuthenticationHandoff(_Model):
    """The provider-hosted authentication step (C-006 AuthenticationHandoff)."""

    authentication_url: str
    expires_at: datetime

    @field_validator("expires_at")
    @classmethod
    def _utc(cls, value: datetime) -> datetime:
        return _as_utc(value)


class ExecutionResult(_Model):
    """The outcome of one provider call (C-006 ExecutionResult)."""

    status: Literal["executed", "authenticating", "failed"]
    external_reference: str | None = None
    reversible: bool
    failure_code: ExecutionFailureCode | None = None
    failure_reason: str | None = Field(default=None, max_length=300)
    authentication: AuthenticationHandoff | None = None

    @model_validator(mode="after")
    def _outcome_is_complete(self) -> ExecutionResult:
        if self.status == "failed" and (self.failure_code is None or not self.failure_reason):
            raise ValueError("a failed execution carries its failure code and reason")
        if self.status == "authenticating" and self.authentication is None:
            raise ValueError("an authenticating execution carries its handoff")
        return self


class UndoResult(_Model):
    """The outcome of one reversal (C-006 UndoResult)."""

    status: Literal["undone", "failed"]
    undo_reference: str | None = Field(default=None, max_length=255)
    failure_code: UndoFailureCode | None = None
    failure_reason: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def _failure_is_complete(self) -> UndoResult:
        if self.status == "failed" and (self.failure_code is None or not self.failure_reason):
            raise ValueError("a failed undo carries its failure code and reason")
        return self


__all__ = [
    "CATEGORY_TARGET",
    "PARAMETER_MODELS",
    "ActionCategory",
    "AuthenticationHandoff",
    "AuthenticationRequest",
    "DataShareParameters",
    "ExecutionRequest",
    "ExecutionResult",
    "MessagingParameters",
    "PurchaseParameters",
    "SchedulingParameters",
    "TargetService",
    "UndoRequest",
    "UndoResult",
    "validate_category_target",
]