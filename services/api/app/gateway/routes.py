"""Router registration for the three frozen HTTP surfaces.

Convention for every domain module: expose one ``router = APIRouter()`` in its
``router.py`` and add exactly one include line here. The module binds its routes
to its frozen contract; this file mounts them and holds no domain rules and no
routes of its own.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.actions.router import router as actions_router
from app.admin.router import router as admin_module_router
from app.connections.router import router as connections_router
from app.conversations.router import internal_router as conversations_internal_router
from app.conversations.router import router as conversations_router
from app.friends.router import router as friends_router
from app.gateway.provider_webhooks import router as provider_webhooks_router
from app.identity.router import router as identity_router
from app.memory.router import internal_router as memory_internal_router
from app.memory.router import router as memory_router
from app.notifications.router import router as notifications_router
from app.policy.router import internal_router as policy_internal_router
from app.policy.router import router as policy_router
from app.safety.router import internal_router as safety_internal_router
from app.safety.router import router as safety_router
from app.shadows.router import router as shadows_router

# C-001: owner and recipient API, mounted at /v1.
owner_router = APIRouter()
owner_router.include_router(identity_router)
owner_router.include_router(shadows_router)
owner_router.include_router(memory_router)
owner_router.include_router(friends_router)
owner_router.include_router(policy_router)
owner_router.include_router(conversations_router)
owner_router.include_router(actions_router)
owner_router.include_router(connections_router)
owner_router.include_router(safety_router)
owner_router.include_router(notifications_router)
# The provider lifecycle relay is a platform endpoint, not a client operation.
# It answers the providers themselves and stays out of the generated client
# document; C-006 describes the boundary it relays across.
owner_router.include_router(provider_webhooks_router)

# C-002: admin API, mounted at /v1/admin.
admin_router = APIRouter()
admin_router.include_router(admin_module_router)

# C-005: private domain-context boundary for the Shadow Runtime. Each module's
# internal router already carries its ``/internal/v1`` prefix and is mounted at
# the application root, never through the owner or admin parents.
internal_router = APIRouter()
internal_router.include_router(conversations_internal_router)
internal_router.include_router(memory_internal_router)
internal_router.include_router(policy_internal_router)
internal_router.include_router(safety_internal_router)
