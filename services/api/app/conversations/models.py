"""ORM models owned by the conversation module (``docs/Umbra/schema.md``; C-001).

The Phase 1 schema spine maps Thread, ThreadParticipant, and Message in
``app.persistence.models.conversations``. Importing the names here keeps the
module's repository pointed at one mapping instead of declaring a second one.
"""

from __future__ import annotations

from app.persistence.models.conversations import Message, Thread, ThreadParticipant

__all__ = ["Message", "Thread", "ThreadParticipant"]
