"""Provider adapter registry (C-006).

One registry binding per provider; no provider branch exists in a route, the
executor, or a schema. Adding a provider adds an adapter module and a binding
here (services/connectors/AGENTS.md).
"""

from __future__ import annotations

from urllib.parse import urlsplit

import httpx

from app.config import Settings
from app.db.models import ConnectionProvider
from app.providers.base import ProviderAdapter, ProviderRuntime
from app.providers.google import GoogleAdapter
from app.providers.microsoft import MicrosoftAdapter
from app.providers.stripe import StripeAdapter


class ProviderRegistry:
    """Build and look up the configured adapters for one process."""

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        runtime = ProviderRuntime(
            timeout=httpx.Timeout(
                settings.provider_read_timeout_seconds,
                connect=settings.provider_connect_timeout_seconds,
            ),
            transport=transport,
        )
        self._adapters: dict[str, ProviderAdapter] = {
            ConnectionProvider.GOOGLE.value: GoogleAdapter(
                settings.provider_credentials(ConnectionProvider.GOOGLE.value),
                audience=settings.google_webhook_audience,
                issuer=settings.google_webhook_issuer,
                jwks_url=settings.google_jwks_url,
                jwks_cache_seconds=settings.google_jwks_cache_seconds,
                clock_skew_seconds=settings.webhook_clock_skew_seconds,
                runtime=runtime,
            ),
            ConnectionProvider.MICROSOFT.value: MicrosoftAdapter(
                settings.provider_credentials(ConnectionProvider.MICROSOFT.value),
                client_state=settings.microsoft_webhook_client_state,
                runtime=runtime,
            ),
            ConnectionProvider.STRIPE.value: StripeAdapter(
                settings.provider_credentials(ConnectionProvider.STRIPE.value),
                webhook_secret=settings.stripe_webhook_secret,
                return_url=_browser_return_url(settings.return_url_allowlist),
                runtime=runtime,
            ),
        }

    def get(self, provider: str) -> ProviderAdapter | None:
        return self._adapters.get(provider)

    def require(self, provider: str) -> ProviderAdapter:
        adapter = self.get(provider)
        if adapter is None:
            raise KeyError(provider)
        return adapter

    def providers(self) -> tuple[str, ...]:
        return tuple(self._adapters)


def _browser_return_url(allowlist: tuple[str, ...]) -> str | None:
    """Return the first web client origin a Stripe hosted step can redirect to.

    Stripe requires an http(s) return target to produce a hosted
    authentication step. The deployment's consent return allowlist names the
    trusted client origins, so the first web origin is the owner's client.
    """
    for entry in allowlist:
        if urlsplit(entry).scheme in {"http", "https"}:
            return entry
    return None


__all__ = ["ProviderRegistry"]
