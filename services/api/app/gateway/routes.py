"""Router skeletons for the two frozen HTTP surfaces.

Domain modules attach their routers to ``owner_router`` or ``admin_router`` as they
land. This module holds no domain rules and no routes of its own.
"""

from __future__ import annotations

from fastapi import APIRouter

# C-001: owner and recipient API, mounted at /v1.
owner_router = APIRouter()

# C-002: admin API, mounted at /v1/admin.
admin_router = APIRouter()
