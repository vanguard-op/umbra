"""Policy rule CRUD and resolution (FEAT-005, C-001, C-005).

The service owns the transaction boundary: every mutation commits before it
returns, and the unit-of-work dependency rolls back on any exception. Analytics
emits only after the commit, so a failed write never reports a change.

Rule changes do not reach into the actions module. An open approval is
re-evaluated by its owner calling :meth:`resolve_for_user` again (or the pure
resolver) against the current rules; the resolver's deterministic result decides
whether the approval still stands.

:meth:`PolicyService.decide` serves the C-005 internal boundary. It only reads
the rule set: the decision is side-effect free and creates no Approval or other
domain record.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ProblemException
from app.persistence.models._common import new_identifier, utcnow
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    PolicyScopeType,
)
from app.persistence.models.policy import PolicyRule
from app.policy.defaults import build_default_rules
from app.policy.repository import (
    PolicyRepository,
    PolicyStore,
    RuleCursor,
    decode_cursor,
    encode_cursor,
)
from app.policy.resolver import (
    PolicyReason,
    PolicyResolution,
    ResolutionScope,
    degraded_resolution,
    resolve_policy,
)
from app.policy.schemas import (
    CreatePolicyRuleRequest,
    PolicyDecisionRequest,
    PolicyDecisionResponse,
    PolicyRulePage,
    PolicyRuleRead,
    UpdatePolicyRuleRequest,
    validate_quiet_window,
    validate_scope,
)
from app.policy.telemetry import emit_policy_rule_changed

logger = logging.getLogger("app.policy")

# Store failures that mean "the rule store cannot answer" rather than a bug in
# the resolver. FEAT-005 requires the degraded answer to be ask, never allow.
_STORE_FAILURES = (SQLAlchemyError, OSError, TimeoutError, ConnectionError)

# The C-005 proposal uses the Action entity's category vocabulary; a rule is
# keyed by the PolicyRule vocabulary (schema.md).
_POLICY_CATEGORY: dict[ActionClass, ActionCategory] = {
    ActionClass.MESSAGING: ActionCategory.MESSAGING,
    ActionClass.SCHEDULING: ActionCategory.SCHEDULING,
    ActionClass.PURCHASE: ActionCategory.PURCHASES,
    ActionClass.DATA_SHARE: ActionCategory.DATA_SHARING,
}

# C-005 reason copy. It names the class of rule that applied, never rule text or
# owner content, so a blocked decision can be explained without exposing the rule.
_REASON_TEXT: dict[PolicyReason, str] = {
    PolicyReason.DEFAULT: "No policy rule matched, so the default policy applies.",
    PolicyReason.GLOBAL_RULE: "An account-wide policy rule applies.",
    PolicyReason.CATEGORY_RULE: "A policy rule for this action category applies.",
    PolicyReason.GROUP_RULE: "A policy rule for this friend group applies.",
    PolicyReason.RELATIONSHIP_RULE: "A policy rule for this relationship applies.",
    PolicyReason.SPEND_LIMIT: "The cost is above the spend limit, so approval is required.",
    PolicyReason.DEGRADED: "Policy is unavailable, so approval is required.",
}


class PolicyStoreUnavailable(Exception):
    """The rule store could not answer a C-005 decision request.

    The internal route maps this to ``dependency_unavailable`` and never to an
    allow decision.
    """


class PolicyService:
    """Create, read, update, delete, and resolve owner policy rules."""

    def __init__(
        self,
        store: PolicyStore,
        *,
        clock: Callable[[], datetime] = utcnow,
    ) -> None:
        self._store = store
        self._clock = clock

    @classmethod
    def for_session(
        cls,
        session: AsyncSession,
        *,
        clock: Callable[[], datetime] = utcnow,
    ) -> PolicyService:
        """Build the service around an existing session, for the identity module.

        Account creation seeds the first-run rules inside its own unit of work,
        which is why the constructor can borrow that session instead of opening a
        second transaction.
        """
        return cls(PolicyRepository(session), clock=clock)

    async def list_rules(
        self,
        user_id: str,
        *,
        scope_type: PolicyScopeType | None = None,
        action_category: ActionCategory | None = None,
        cursor: str | None = None,
        limit: int = 50,
    ) -> PolicyRulePage:
        """Return one owner-scoped cursor page, newest last."""
        after: RuleCursor | None = None
        if cursor:
            try:
                after = decode_cursor(cursor)
            except ValueError as exc:
                raise ProblemException(
                    status=400,
                    detail="The paging cursor is not readable.",
                ) from exc

        rules = list(
            await self._store.list_rules(
                user_id,
                scope_type=scope_type,
                action_category=action_category,
                after=after,
                limit=limit + 1,
            )
        )
        page = rules[:limit]
        has_more = len(rules) > limit
        return PolicyRulePage(
            items=[PolicyRuleRead.model_validate(rule) for rule in page],
            nextCursor=encode_cursor(page[-1]) if has_more and page else None,
        )

    async def get_rule(self, user_id: str, rule_id: str) -> PolicyRuleRead:
        """Read one rule the caller owns, or answer 404."""
        rule = await self._store.get_rule(user_id, rule_id)
        if rule is None:
            raise ProblemException(status=404, detail="The policy rule was not found.")
        return PolicyRuleRead.model_validate(rule)

    async def create_rule(
        self,
        user_id: str,
        request: CreatePolicyRuleRequest,
    ) -> PolicyRuleRead:
        """Create a rule, rejecting a second rule for the same scope and category."""
        conflict = await self._store.find_conflict(
            user_id,
            scope_type=request.scope_type,
            scope_id=request.scope_id,
            action_category=request.action_category,
        )
        if conflict is not None:
            raise ProblemException(
                status=409,
                detail="A rule already covers this scope and action category.",
            )

        now = self._clock()
        rule = PolicyRule(
            id=new_identifier(),
            user_id=user_id,
            scope_type=request.scope_type,
            scope_id=request.scope_id,
            action_category=request.action_category,
            decision=request.decision,
            spend_limit_cents=request.spend_limit_cents,
            quiet_start=request.quiet_start,
            quiet_end=request.quiet_end,
            approval_window_minutes=request.approval_window_minutes,
            created_at=now,
            updated_at=now,
        )
        await self._store.add(rule)
        await self._store.commit()
        emit_policy_rule_changed(rule)
        return PolicyRuleRead.model_validate(rule)

    async def update_rule(
        self,
        user_id: str,
        rule_id: str,
        request: UpdatePolicyRuleRequest,
    ) -> PolicyRuleRead:
        """Apply a partial update after re-checking scope, quiet hours, and conflicts."""
        rule = await self._store.get_rule(user_id, rule_id)
        if rule is None:
            raise ProblemException(status=404, detail="The policy rule was not found.")

        changes = request.model_dump(exclude_unset=True)
        scope_type, scope_id = self._merged_scope(rule, changes)
        try:
            validate_scope(scope_type, scope_id)
        except ValueError as exc:
            raise ProblemException(status=422, detail=str(exc)) from exc

        quiet_start, quiet_end = self._merged_quiet_hours(rule, changes)
        if (quiet_start is None) != (quiet_end is None):
            raise ProblemException(
                status=422,
                detail="quietStart and quietEnd must be supplied together.",
            )
        if quiet_start is not None and quiet_end is not None:
            try:
                validate_quiet_window(quiet_start, quiet_end)
            except ValueError as exc:
                raise ProblemException(status=422, detail=str(exc)) from exc

        action_category = changes.get("action_category", rule.action_category)
        conflict = await self._store.find_conflict(
            user_id,
            scope_type=scope_type,
            scope_id=scope_id,
            action_category=action_category,
            exclude_rule_id=rule.id,
        )
        if conflict is not None:
            raise ProblemException(
                status=409,
                detail="A rule already covers this scope and action category.",
            )

        rule.scope_type = scope_type
        rule.scope_id = scope_id
        rule.action_category = action_category
        if "decision" in changes:
            rule.decision = changes["decision"]
        if "spend_limit_cents" in changes:
            # C-001 revision 9: an explicit null clears the saved ceiling, while
            # omitting the property leaves it unchanged. ``exclude_unset`` above
            # keeps that distinction; the resolver reads a cleared ceiling as no
            # cap, which is not the same as zero.
            rule.spend_limit_cents = changes["spend_limit_cents"]
        rule.quiet_start = quiet_start
        rule.quiet_end = quiet_end
        if "approval_window_minutes" in changes:
            rule.approval_window_minutes = changes["approval_window_minutes"]
        rule.updated_at = self._clock()

        await self._store.commit()
        emit_policy_rule_changed(rule)
        return PolicyRuleRead.model_validate(rule)

    async def delete_rule(self, user_id: str, rule_id: str) -> None:
        """Delete one owned rule and restore the broader default for its scope."""
        rule = await self._store.get_rule(user_id, rule_id)
        if rule is None:
            raise ProblemException(status=404, detail="The policy rule was not found.")
        await self._store.delete(rule)
        await self._store.commit()
        emit_policy_rule_changed(rule)

    async def delete_group_rules(
        self, user_id: str, group_id: str
    ) -> list[PolicyRuleRead]:
        """Delete every rule the owner scoped to one friend group.

        FEAT-005 and Screen 26 make deleting a group remove its group-scoped
        rules, so the rule deletion joins the friend graph's unit of work instead
        of committing here: nothing is half-deleted when a later step fails. The
        caller emits EVT-027 for each returned rule once its unit of work commits.
        """
        rules = await self._store.delete_group_rules(user_id, group_id)
        return [PolicyRuleRead.model_validate(rule) for rule in rules]

    async def seed_defaults(
        self,
        user_id: str,
        *,
        commit: bool = True,
    ) -> list[PolicyRule]:
        """Create the first-run rules the account is missing.

        Existing rules are left untouched, so a retried account creation cannot
        duplicate a default or overwrite an owner's edit. Account creation passes
        ``commit=False`` so the seed joins the account's unit of work and the two
        commit together; a standalone call commits its own rows.
        """
        rules = build_default_rules(user_id, now=self._clock())
        created: list[PolicyRule] = []
        for rule in rules:
            conflict = await self._store.find_conflict(
                user_id,
                scope_type=rule.scope_type,
                scope_id=rule.scope_id,
                action_category=rule.action_category,
            )
            if conflict is None:
                await self._store.add(rule)
                created.append(rule)
        if created and commit:
            await self._store.commit()
        return created

    async def resolve_for_user(
        self,
        user_id: str,
        *,
        action_category: ActionCategory,
        scope: ResolutionScope | None = None,
        spend_cents: int | None = None,
        now: datetime | None = None,
    ) -> PolicyResolution:
        """Resolve one action, falling back to a degraded ask if the store fails."""
        try:
            rules = await self._store.rules_for_decision(user_id, action_category)
        except _STORE_FAILURES as exc:
            # The failure class is enough to alert on; the exception text can
            # carry a connection string or SQL fragment.
            logger.warning(
                "policy rule store unavailable; returning degraded ask",
                extra={"errorType": type(exc).__name__},
            )
            return degraded_resolution()
        return resolve_policy(
            rules,
            action_category=action_category,
            now=now or self._clock(),
            scope=scope,
            spend_cents=spend_cents,
        )

    async def decide(self, request: PolicyDecisionRequest) -> PolicyDecisionResponse:
        """Answer one C-005 decision without writing a domain record.

        The request carries the relationship and group scope the thread context
        returned, so relationship- and group-scoped rules participate with the
        FEAT-005 precedence. When the scope is absent, only category- and
        global-scoped rules can match; the engine never infers one. A store
        failure raises instead of falling back to the degraded ``ask``, because
        C-005 declares ``dependency_unavailable`` for this boundary and the
        runtime maps it to its own fallback.
        """
        action_category = _POLICY_CATEGORY[request.proposed_action.category]
        scope = ResolutionScope(
            relationship_id=(
                request.scope.friendship_id if request.scope is not None else None
            ),
            group_ids=frozenset(
                request.scope.group_ids if request.scope is not None else ()
            ),
        )
        evaluated_at = self._clock()
        try:
            rules = await self._store.rules_for_decision(
                request.owner_user_id,
                action_category,
            )
        except _STORE_FAILURES as exc:
            # The failure class is enough to alert on; the exception text can
            # carry a connection string or SQL fragment.
            logger.warning(
                "policy rule store unavailable; refusing to answer",
                extra={"errorType": type(exc).__name__},
            )
            raise PolicyStoreUnavailable() from exc

        resolution = resolve_policy(
            rules,
            action_category=action_category,
            now=evaluated_at,
            scope=scope,
            spend_cents=request.proposed_action.cost_cents,
        )
        return PolicyDecisionResponse(
            decisionId=new_identifier(),
            decision=resolution.decision,
            matchedRuleId=resolution.matched_rule_id,
            approvalWindowMinutes=resolution.approval_window_minutes,
            reason=_REASON_TEXT[resolution.reason],
            evaluatedAt=evaluated_at,
        )

    @staticmethod
    def _merged_scope(
        rule: PolicyRule,
        changes: dict[str, object],
    ) -> tuple[PolicyScopeType, str | None]:
        if "scope_type" in changes:
            scope_type = changes["scope_type"]
        else:
            scope_type = rule.scope_type
        if not isinstance(scope_type, PolicyScopeType):
            raise ProblemException(status=422, detail="scopeType is not acceptable.")

        if "scope_type" in changes:
            # Moving to a broad scope clears the identifier even when the client
            # omitted it; moving to a scoped type must send one explicitly.
            raw_scope_id = changes.get("scope_id")
        else:
            raw_scope_id = changes.get("scope_id", rule.scope_id)
        if raw_scope_id is not None and not isinstance(raw_scope_id, str):
            raise ProblemException(status=422, detail="scopeId is not acceptable.")
        return scope_type, raw_scope_id

    @staticmethod
    def _merged_quiet_hours(
        rule: PolicyRule,
        changes: dict[str, object],
    ) -> tuple[str | None, str | None]:
        quiet_start = changes.get("quiet_start", rule.quiet_start)
        quiet_end = changes.get("quiet_end", rule.quiet_end)
        for value in (quiet_start, quiet_end):
            if value is not None and not isinstance(value, str):
                raise ProblemException(status=422, detail="quiet hours are not acceptable.")
        return quiet_start, quiet_end
