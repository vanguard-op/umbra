"""Provider lifecycle webhook verification and application (C-006).

The API Gateway relays the provider's exact body and signature header. The
connector verifies the signature over the raw bytes, applies the grant state
change, and returns the normalized event for the gateway to route. A repeated
provider event is a no-op that returns ``duplicate: true``.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime

from app.db.models import ConnectionStatus
from app.problems import ProblemError
from app.providers.base import ProviderEvent
from app.providers.registry import ProviderRegistry
from app.revocation import RevocationService

logger = logging.getLogger("app.webhooks")

# A provider-reported revocation and a payment-method invalidation both leave
# the grant unusable and the connection record in place, so Connections can
# offer a reconnect. Only an owner revocation is final (NFR-035).
_REVOCATION_KINDS = {"grant_revoked", "payment_method_expired"}


@dataclass(frozen=True)
class WebhookAck:
    """The normalized acknowledgement the gateway receives."""

    accepted: bool
    duplicate: bool
    event: ProviderEvent | None


class LifecycleWebhooks:
    """Verify and apply provider lifecycle notifications."""

    def __init__(
        self,
        *,
        registry: ProviderRegistry,
        redis,
        revocation: RevocationService,
        replay_ttl_seconds: int,
        replay_prefix: str = "connector:webhook:seen",
    ) -> None:
        self._registry = registry
        self._redis = redis
        self._revocation = revocation
        self._replay_ttl = replay_ttl_seconds
        self._prefix = replay_prefix

    async def receive(
        self,
        *,
        provider: str,
        raw_body: bytes,
        signature: str | None,
        received_at: datetime,
    ) -> WebhookAck:
        """Verify, deduplicate, and apply one provider notification."""
        adapter = self._registry.get(provider)
        if adapter is None:
            raise ProblemError(
                status=422,
                code="invalid_parameters",
                detail="The provider is not supported.",
            )
        if not await adapter.verify_webhook(raw_body=raw_body, signature=signature):
            raise ProblemError(
                status=401,
                code="invalid_signature",
                detail="The provider signature does not verify over the raw body.",
            )
        try:
            event = adapter.parse_webhook(raw_body=raw_body)
        except ValueError as exc:
            raise ProblemError(
                status=400,
                code="malformed_request",
                detail="The provider notification could not be parsed.",
            ) from exc

        # The provider event id is not uniform; the digest of the exact body is.
        digest = hashlib.sha256(f"{provider}:".encode("ascii") + raw_body).hexdigest()
        key = f"{self._prefix}:{provider}:{digest}"
        reserved = await self._redis.set(key, "1", ex=self._replay_ttl, nx=True)
        if not reserved:
            return WebhookAck(accepted=True, duplicate=True, event=event)

        try:
            await self._apply(event, received_at=received_at)
        except Exception:
            # Release the reservation so a provider retry can apply the event.
            await self._redis.delete(key)
            raise

        logger.info(
            "provider webhook applied",
            extra={
                "provider": provider,
                "connectionId": event.connection_id,
                "reason": event.kind,
            },
        )
        return WebhookAck(accepted=True, duplicate=False, event=event)

    async def _apply(self, event: ProviderEvent, *, received_at: datetime) -> None:
        if event.kind not in _REVOCATION_KINDS:
            return
        if not event.connection_id:
            # A notification that names no connector grant changes no state; the
            # gateway still receives the normalized event (C-006).
            return
        # The provider's revocation or invalidation takes the same path as an
        # owner revocation — commit the unusable state, then delete the vault
        # secret — but records the reconnect state rather than a final revoke.
        await self._revocation.revoke(
            event.connection_id,
            status=ConnectionStatus.ERROR,
            reason=event.kind,
        )


__all__ = ["LifecycleWebhooks", "WebhookAck"]
