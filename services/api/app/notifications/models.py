"""ORM models owned by notifications (``docs/Umbra/schema.md``; C-001).

NotificationPreference is mapped once in the Phase 1 schema spine. Importing it
here points the module's repository at that mapping instead of declaring a second
one; the module owns no other table.
"""

from __future__ import annotations

from app.persistence.models.notifications import NotificationPreference

__all__ = ["NotificationPreference"]
