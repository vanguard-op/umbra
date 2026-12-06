"""Provider adapter registry (C-006).

One registry binding per provider; no provider branch exists in a route, the
executor, or a schema. Adding a provider adds an adapter module and a binding
here (services/connectors/AGENTS.md).
"""

from __future__ import annotations

import httpx

from app.config import Settings
from app.db.models import ConnectionProvider
from app.providers.base import ProviderAdapter, ProviderRuntime
from app.providers.google import GoogleAdapter
from app.providers.microsoft import MicrosoftAdapter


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
                runtime=runtime,
            ),
            ConnectionProvider.MICROSOFT.value: MicrosoftAdapter(
                settings.provider_credentials(ConnectionProvider.MICROSOFT.value),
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


__all__ = ["ProviderRegistry"]
