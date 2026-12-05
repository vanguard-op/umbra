"""ADK agent and runner construction for the Shadow Runtime (C-003).

The runtime never calls a provider SDK directly. Each capability is one ADK
``LlmAgent`` whose model is the Model Gateway adapter, so ADK drives request
assembly, the model turn, and the session write while the runtime keeps its
pinned generation parameters and typed failure mapping. Instruction text comes
only from the active prompt artifact; thread content enters as data.

See ``services/shadow-runtime/AGENTS.md`` for the agent surface and
``docs/Umbra/architecture.md`` for the committed ADK runtime.
"""

from __future__ import annotations

from shadow_runtime.agents.model_gateway_llm import ModelGatewayLlm
from shadow_runtime.agents.prompting import compose_capability_request
from shadow_runtime.agents.runner import (
    AGENT_NAME_BY_CAPABILITY,
    Generation,
    ShadowAgentRunner,
    build_agent,
)
from shadow_runtime.agents.session_service import RedisAgentSessionService

__all__ = [
    "AGENT_NAME_BY_CAPABILITY",
    "Generation",
    "ModelGatewayLlm",
    "RedisAgentSessionService",
    "ShadowAgentRunner",
    "build_agent",
    "compose_capability_request",
]
