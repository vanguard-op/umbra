"""ORM entities the identity module owns.

``app.persistence.models`` is the single mapping of the Phase 1 schema spine
(``docs/Umbra/schema.md``). This module re-exports the account and policy tables it
writes so the identity layer imports them by their module home instead of reaching
into another module's model file.
"""

from __future__ import annotations

from app.persistence.models import PolicyRule, User

__all__ = ["PolicyRule", "User"]
