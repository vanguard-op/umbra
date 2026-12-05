"""Trust and Safety admin API safety slice (C-002; FEAT-011, FEAT-014).

This package owns the Phase 1 admin surface: staff second-factor sign-in, the
role-scoped staff session, one case with its thread and message context, safety
hold clearance, case resolution, and the append-only audit entry written inside
the privileged transaction. The queue, metrics, audit search, and suspension
operations remain Phase 2 (FEAT-014).
"""

from __future__ import annotations

__all__: list[str] = []
