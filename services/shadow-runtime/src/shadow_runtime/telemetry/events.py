"""Model-call telemetry (EVT-029) with no owner content.

Every Model Gateway call emits ``model_call_completed`` with its status,
capability, resolved model version, token counts, cost, latency, and correlation
id. Message text, memory content, and model output text never enter a telemetry
record (``docs/Umbra/analytics.md``).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

from shadow_runtime.telemetry.logging import current_correlation_id

logger = logging.getLogger("shadow_runtime.telemetry")

EVENT_MODEL_CALL_COMPLETED = "model_call_completed"


@dataclass(frozen=True)
class ModelCallRecord:
    """The allowlisted fields of one model-call event."""

    status: Literal["completed", "failed"]
    capability: str
    modelVersion: str
    inputTokens: int = 0
    outputTokens: int = 0
    totalTokens: int = 0
    costMicros: int = 0
    latencyMs: int = 0
    failureClass: str | None = None


class Telemetry:
    """Emit the event taxonomy through the structured logger."""

    def model_call_completed(self, record: ModelCallRecord) -> None:
        """Emit EVT-029 for one model call, success or typed failure."""
        payload: dict[str, object] = {
            "event": EVENT_MODEL_CALL_COMPLETED,
            "status": record.status,
            "capability": record.capability,
            "modelVersion": record.modelVersion,
            "inputTokens": record.inputTokens,
            "outputTokens": record.outputTokens,
            "totalTokens": record.totalTokens,
            "costMicros": record.costMicros,
            "latencyMs": record.latencyMs,
            "correlationId": current_correlation_id(),
        }
        if record.failureClass:
            payload["failureClass"] = record.failureClass
        logger.info("model call completed", extra=payload)
