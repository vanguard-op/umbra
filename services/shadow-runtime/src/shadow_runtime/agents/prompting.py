"""Map one ADK request onto the C-004 capability request.

ADK owns instruction and content assembly. This module only converts the final
``LlmRequest`` material into the typed wire shape; it contains no instruction
text and reads no prompt artifact.
"""

from __future__ import annotations

from google.genai import types

from shadow_runtime.config import GenerationPin, Settings
from shadow_runtime.models.capabilities import (
    CapabilityRequest,
    ContentItem,
    ContentRole,
    GenerationParameters,
    ModelCapability,
)

MAX_INPUT_ITEMS = 64
MAX_ITEM_TEXT = 32000


def compose_capability_request(
    *,
    system_instruction: str,
    contents: list[types.Content],
    pin: GenerationPin,
    settings: Settings,
) -> CapabilityRequest:
    """Map one ADK system instruction and content list onto C-004."""
    items = [
        ContentItem(
            role=ContentRole.SYSTEM,
            kind="text",
            text=system_instruction[:MAX_ITEM_TEXT],
        )
    ]

    for content in contents:
        if len(items) >= MAX_INPUT_ITEMS:
            break
        role = ContentRole.ASSISTANT if content.role == "model" else ContentRole.USER
        for part in content.parts or []:
            if len(items) >= MAX_INPUT_ITEMS:
                break
            if not part.text:
                continue
            items.append(
                ContentItem(
                    role=role,
                    kind="text",
                    text=part.text[:MAX_ITEM_TEXT],
                )
            )

    return CapabilityRequest(
        capability=ModelCapability.GENERATION,
        modelVersion=pin.model_version,
        input=items,
        parameters=GenerationParameters(
            temperature=pin.temperature,
            topP=pin.top_p,
            seed=pin.seed,
            maxOutputTokens=settings.max_output_tokens,
        ),
    )
