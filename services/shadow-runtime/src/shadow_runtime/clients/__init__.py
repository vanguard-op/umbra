"""Typed clients for the Model Gateway and domain services.

This package is the only boundary for model and domain-service calls. No
provider SDK is imported anywhere else, and no client logs request or response
content.
"""

from shadow_runtime.clients.base import (
    ClientFailure,
    MalformedUpstream,
    ServiceUnavailable,
    UpstreamRejected,
)
from shadow_runtime.clients.conversation import (
    ConversationClient,
    SessionMessageSearchRequest,
    SessionMessageSearchResponse,
)
from shadow_runtime.clients.memory import MemoryClient
from shadow_runtime.clients.model_gateway import ModelGatewayClient
from shadow_runtime.clients.policy import PolicyClient
from shadow_runtime.clients.safety import SafetyClient

__all__ = [
    "ClientFailure",
    "ConversationClient",
    "MalformedUpstream",
    "MemoryClient",
    "ModelGatewayClient",
    "PolicyClient",
    "SafetyClient",
    "ServiceUnavailable",
    "SessionMessageSearchRequest",
    "SessionMessageSearchResponse",
    "UpstreamRejected",
]
