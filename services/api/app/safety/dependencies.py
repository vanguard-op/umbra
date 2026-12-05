"""Composition for the safety routes and the C-005 classification boundary.

The classifier is a C-004 adapter; a test or deployment may replace it on
``app.state`` before the first request. The report service reads thread and
message visibility through the Conversation Service, never its tables. The
report write runs in its own unit of work and the service owns the transaction.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request

from app.conversations.dependencies import get_conversation_service
from app.conversations.service import ConversationService
from app.gateway.dependencies import get_database
from app.identity.service import AccountSuspensionService
from app.persistence.database import Database
from app.safety.classifier import ModelGatewaySafetyClassifier, SafetyClassifier
from app.safety.config import get_safety_settings
from app.safety.events import SafetyAnalytics
from app.safety.service import MinorSuspensionGateway, ReportService, SafetyService


def get_safety_classifier(request: Request) -> SafetyClassifier:
    """Return the injected classifier or the one the C-004 boundary needs."""
    injected = getattr(request.app.state, "safety_classifier", None)
    if injected is not None:
        return injected
    settings = get_safety_settings()
    return ModelGatewaySafetyClassifier(
        base_url=settings.model_gateway_url,
        model_version=settings.classification_model_version,
        timeout_seconds=settings.classification_timeout_seconds,
    )


def get_safety_analytics() -> SafetyAnalytics:
    """Return the analytics emitter shared by the safety routes."""
    return SafetyAnalytics()


async def get_report_service(
    database: Annotated[Database, Depends(get_database)],
    conversations: Annotated[ConversationService, Depends(get_conversation_service)],
) -> AsyncIterator[ReportService]:
    """Build the report service around the process database and its boundary."""
    yield ReportService(
        database=database,
        conversations=conversations,
        analytics=get_safety_analytics(),
    )


def get_minor_suspensions(
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> MinorSuspensionGateway:
    """Return the identity suspension operation, or the test double on state."""
    injected = getattr(request.app.state, "minor_suspensions", None)
    if injected is not None:
        return injected
    return AccountSuspensionService(database=database)


async def get_safety_service(
    classifier: Annotated[SafetyClassifier, Depends(get_safety_classifier)],
    conversations: Annotated[ConversationService, Depends(get_conversation_service)],
    minor_suspensions: Annotated[MinorSuspensionGateway, Depends(get_minor_suspensions)],
) -> AsyncIterator[SafetyService]:
    """Build the safety service around its classifier and the thread reader."""
    settings = get_safety_settings()
    yield SafetyService(
        classifier=classifier,
        conversations=conversations,
        settings_threshold=settings.risk_threshold,
        minor_suspensions=minor_suspensions,
        analytics=get_safety_analytics(),
    )


__all__ = [
    "get_minor_suspensions",
    "get_report_service",
    "get_safety_classifier",
    "get_safety_service",
]
