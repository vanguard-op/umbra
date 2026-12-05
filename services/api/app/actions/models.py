"""ORM models owned by the actions module (``docs/Umbra/schema.md``; C-001).

The Phase 1 schema spine maps Action and Approval in
``app.persistence.models.actions``. Importing the names here keeps the module's
repository pointed at one mapping instead of declaring a second one.
"""

from __future__ import annotations

from app.persistence.models.actions import Action, Approval

__all__ = ["Action", "Approval"]
