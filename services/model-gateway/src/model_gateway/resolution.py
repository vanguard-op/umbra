"""Input reference resolution port for C-004.

The contract carries identifiers only. The gateway stores no owner content and
does not reach a domain store itself, so a deployment-supplied resolver turns
the opaque references into the text the provider adapter receives. When no
resolver is wired, the capability call fails with the contract's configuration
class instead of forwarding unresolved identifiers to a provider.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from model_gateway.contract import InputReference
from model_gateway.errors import GatewayError


@dataclass(frozen=True, slots=True)
class ResolvedInput:
    """The content a resolver produced for one capability call."""

    text: str


class InputResolver(Protocol):
    """Resolves opaque references into the content a provider call needs."""

    async def resolve(self, references: Sequence[InputReference], /) -> ResolvedInput: ...


class UnconfiguredInputResolver:
    """Resolver used when the deployment wires no content resolution."""

    async def resolve(self, references: Sequence[InputReference], /) -> ResolvedInput:
        raise GatewayError.configuration("Input reference resolution is not configured.")
