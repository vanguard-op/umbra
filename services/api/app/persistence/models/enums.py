"""Enumerated values shared by the Phase 1 schema spine.

Every enum mirrors the ``enum`` list of the matching entity in
``docs/Umbra/schema.md``; the values are stored by name, so the database and the
API cannot drift apart.
"""

from __future__ import annotations

from enum import StrEnum


class UserLocale(StrEnum):
    EN_US = "en-US"
    EN_GB = "en-GB"


class UserRole(StrEnum):
    USER = "user"
    SUPPORT = "support"
    TRUST_SAFETY = "trust_safety"
    TRUST_SAFETY_LEAD = "trust_safety_lead"


class UserStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    PENDING = "pending"
    DELETED = "deleted"


class ShadowTone(StrEnum):
    PLAIN = "plain"
    WARM = "warm"
    FORMAL = "formal"


class ShadowFormality(StrEnum):
    CASUAL = "casual"
    NEUTRAL = "neutral"
    FORMAL = "formal"


class ReplyLength(StrEnum):
    BRIEF = "brief"
    BALANCED = "balanced"
    DETAILED = "detailed"


class EmojiUse(StrEnum):
    NEVER = "never"
    SPARING = "sparing"
    FREQUENT = "frequent"


class ShadowStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    REVOKED = "revoked"


class MemoryKind(StrEnum):
    PREFERENCE = "preference"
    BOUNDARY = "boundary"
    RELATIONSHIP = "relationship"
    FACT = "fact"


class MemoryStatus(StrEnum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    CORRECTED = "corrected"
    DELETED = "deleted"


class FriendshipStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    REVOKED = "revoked"
    BLOCKED = "blocked"


class ShadowConsent(StrEnum):
    NONE = "none"
    ONE_TIME = "one_time"
    PERSISTENT = "persistent"


class InviteStatus(StrEnum):
    PENDING = "pending"
    RESOLVED = "resolved"
    EXPIRED = "expired"
    REVOKED = "revoked"


class PolicyScopeType(StrEnum):
    GLOBAL = "global"
    CATEGORY = "category"
    RELATIONSHIP = "relationship"
    GROUP = "group"


class ActionCategory(StrEnum):
    MESSAGING = "messaging"
    SCHEDULING = "scheduling"
    PURCHASES = "purchases"
    DATA_SHARING = "data_sharing"


class PolicyDecision(StrEnum):
    ALLOW = "allow"
    ASK = "ask"
    BLOCK = "block"


class ThreadKind(StrEnum):
    SHADOW_SHADOW = "shadow_shadow"
    OWNER_SHADOW = "owner_shadow"


class ThreadStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"


class DisclosureState(StrEnum):
    LABELED = "labeled"
    ACKNOWLEDGED = "acknowledged"


class ParticipantRole(StrEnum):
    OWNER = "owner"
    RECIPIENT = "recipient"
    OBSERVER = "observer"


class SenderType(StrEnum):
    HUMAN = "human"
    SHADOW = "shadow"
    SYSTEM = "system"


class MessageStatus(StrEnum):
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    HELD = "held"
    BLOCKED = "blocked"


class ThreadProposalStatus(StrEnum):
    PROPOSED = "proposed"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class MessageHoldCategory(StrEnum):
    SELF_HARM = "self_harm"
    VIOLENCE = "violence"
    SEXUAL = "sexual"
    COERCION = "coercion"
    UNCLASSIFIED = "unclassified"


class MessageHoldStatus(StrEnum):
    HELD = "held"
    CLEARED = "cleared"
    BLOCKED = "blocked"


class ActionClass(StrEnum):
    MESSAGING = "messaging"
    SCHEDULING = "scheduling"
    PURCHASE = "purchase"
    DATA_SHARE = "data_share"


class TargetService(StrEnum):
    EMAIL = "email"
    CALENDAR = "calendar"
    STRIPE = "stripe"
    NONE = "none"


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ActionStatus(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    AUTHENTICATING = "authenticating"
    DENIED = "denied"
    EXECUTED = "executed"
    FAILED = "failed"
    UNDONE = "undone"
    CANCELLED = "cancelled"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"


class ConnectionProvider(StrEnum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    STRIPE = "stripe"


class ConnectionStatus(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"
    ERROR = "error"


class ReportCategory(StrEnum):
    HARASSMENT = "harassment"
    IMPERSONATION = "impersonation"
    SEXUAL = "sexual"
    SELF_HARM = "self_harm"
    SPAM = "spam"
    PRIVACY = "privacy"
    SAFETY = "safety"


class ReportSource(StrEnum):
    USER = "user"
    SAFETY_CHECK = "safety_check"


class ReportStatus(StrEnum):
    OPEN = "open"
    TRIAGED = "triaged"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class ActorRole(StrEnum):
    USER = "user"
    SUPPORT = "support"
    TRUST_SAFETY = "trust_safety"
    TRUST_SAFETY_LEAD = "trust_safety_lead"
    SYSTEM = "system"


class AuditTargetType(StrEnum):
    USER = "user"
    SHADOW = "shadow"
    THREAD = "thread"
    MESSAGE = "message"
    ACTION = "action"
    REPORT = "report"


class NotificationChannel(StrEnum):
    PUSH = "push"
    EMAIL = "email"
    BOTH = "both"
    NONE = "none"


class DigestState(StrEnum):
    HELD = "held"
    DELIVERED = "delivered"
    FAILED = "failed"


class DigestItemCategory(StrEnum):
    RESOLVED_THREAD = "resolved_thread"
    EXECUTED_ACTION = "executed_action"
    PENDING_APPROVAL = "pending_approval"
    UNFINISHED = "unfinished"


class DigestTargetType(StrEnum):
    THREAD = "thread"
    ACTION = "action"
