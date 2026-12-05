"""ORM entities the identity module owns.

``app.persistence.models`` is the single mapping of the Phase 1 schema spine
(``docs/Umbra/schema.md``). This module re-exports the account table it writes so the
identity layer imports it by its module home instead of reaching into the shared
model file.
"""

from __future__ import annotations

from app.persistence.models import PasskeyCredential, User

__all__ = ["PasskeyCredential", "User"]
