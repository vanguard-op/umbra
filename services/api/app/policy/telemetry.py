"""Policy analytics events (EVT-027, FEAT-005).

``policy_rule_changed`` carries only the three properties the taxonomy names:
``actionCategory``, ``decision``, and ``scopeType``. It is emitted through the
structured logger after the rule transaction commits, so a rolled-back write never
produces an event. Rule text, quiet hours, and spend limits stay out of the
payload (``docs/Umbra/analytics.md``).
"""

from __future__ import annotations

import logging

from app.persistence.models.policy import PolicyRule

logger = logging.getLogger("app.telemetry")

EVENT_POLICY_RULE_CHANGED = "policy_rule_changed"
EVENT_ID_POLICY_RULE_CHANGED = "EVT-027"


def emit_policy_rule_changed(rule: PolicyRule) -> None:
    """Emit EVT-027 for one committed create, update, or delete."""
    logger.info(
        "policy rule changed",
        extra={
            "event_id": EVENT_ID_POLICY_RULE_CHANGED,
            "event": EVENT_POLICY_RULE_CHANGED,
            "actionCategory": rule.action_category.value,
            "decision": rule.decision.value,
            "scopeType": rule.scope_type.value,
        },
    )
