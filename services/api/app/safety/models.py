"""ORM models owned by the safety module (``docs/Umbra/schema.md``; C-001).

The Phase 1 schema spine maps Report in ``app.persistence.models.safety``.
Importing the name here keeps the module's repository pointed at the one mapping
instead of declaring a second one.
"""

from __future__ import annotations

from app.persistence.models.safety import Report

__all__ = ["Report"]
