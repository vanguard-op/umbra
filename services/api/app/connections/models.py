"""ORM model owned by the connections module (``docs/Umbra/schema.md``; C-001).

Connection is mapped once in the schema spine. Importing it here points the
module's repository at that mapping instead of declaring a second one.
"""

from __future__ import annotations

from app.persistence.models.connections import Connection

__all__ = ["Connection"]
