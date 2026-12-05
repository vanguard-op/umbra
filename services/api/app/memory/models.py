"""ORM models owned by the memory service (``docs/Umbra/schema.md``; C-001).

The Phase 1 schema spine maps ShadowMemory in ``app.persistence.models.memory``.
Importing the name here keeps the module's repository pointed at one mapping
instead of declaring a second one. The vector index is a separate store and is
not a schema entity, so it is defined by :mod:`app.memory.index`, not here.
"""

from __future__ import annotations

from app.persistence.models.memory import ShadowMemory

__all__ = ["ShadowMemory"]
