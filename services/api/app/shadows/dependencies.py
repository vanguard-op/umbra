"""Composition for the shadow routes."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends

from app.gateway.dependencies import get_database
from app.identity.config import get_identity_settings
from app.persistence.database import Database
from app.shadows.preview import HttpTonePreviewClient, TonePreviewConnection
from app.shadows.repository import SqlShadowStore
from app.shadows.service import ShadowService


async def get_shadow_service(
    database: Annotated[Database, Depends(get_database)],
) -> AsyncIterator[ShadowService]:
    """Build the shadow service around one request-scoped session."""
    settings = get_identity_settings()
    async with database.session() as session:
        yield ShadowService(
            shadows=SqlShadowStore(session),
            model_version=settings.shadow_model_version,
            commit=session.commit,
            previews=HttpTonePreviewClient(TonePreviewConnection.from_environment()),
        )


ShadowServiceDep = Annotated[ShadowService, Depends(get_shadow_service)]
