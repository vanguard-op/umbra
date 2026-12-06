"""Memory analytics events (EVT-030; FEAT-002, Screen 17).

``memory_corrected`` carries only the memory kind. The statement, its source
links, and every other memory field stay out of the payload, so the event rate
can be read beside the NFR-022 extraction bar without storing memory text
(``docs/Umbra/analytics.md``). The emitter runs after the correction's
transaction commits, so a rejected PATCH never produces an event.
"""

from __future__ import annotations

import logging

from app.persistence.models.enums import MemoryKind
from app.telemetry.logging import current_correlation_id

logger = logging.getLogger("app.memory.telemetry")

EVENT_MEMORY_CORRECTED = "memory_corrected"
EVENT_ID_MEMORY_CORRECTED = "EVT-030"


def emit_memory_corrected(*, user_id: str, kind: MemoryKind) -> None:
    """Emit EVT-030 for one committed correction of an active memory."""
    logger.info(
        "memory corrected",
        extra={
            "event": EVENT_MEMORY_CORRECTED,
            "eventId": EVENT_ID_MEMORY_CORRECTED,
            "userId": user_id,
            "kind": kind.value,
            "correlationId": current_correlation_id(),
        },
    )
