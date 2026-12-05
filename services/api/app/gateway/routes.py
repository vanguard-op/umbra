"""Router registration for the two frozen HTTP surfaces.

Convention for every domain module: expose one ``router = APIRouter()`` in its
``router.py`` and add exactly one include line here. The module binds its routes
to its frozen contract; this file mounts them and holds no domain rules and no
routes of its own.
"""

from __future__ import annotations

from fastapi import APIRouter

# C-001: owner and recipient API, mounted at /v1.
owner_router = APIRouter()

# C-002: admin API, mounted at /v1/admin.
admin_router = APIRouter()
