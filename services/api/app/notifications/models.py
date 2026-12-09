"""ORM models owned by notifications (docs/Umbra/schema.md; C-001).

NotificationPreference, Digest, and DigestItem are mapped once in the Phase 1
schema spine. Importing them here points the module's repository at those
mappings instead of declaring a second one.
"""

from __future__ import annotations

from app.persistence.models.notifications import (
    Digest,
    DigestItem,
    NotificationPreference,
)

__all__ = ["Digest", "DigestItem", "NotificationPreference"]
