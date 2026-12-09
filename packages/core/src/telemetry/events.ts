/**
 * Event taxonomy for product analytics (EVT-001 through EVT-044).
 *
 * `EVENT_IDS` is the single registry of event names. `EventPayloads` declares the event-specific
 * fields each name carries; the dispatcher adds the common envelope from `TelemetryContext`.
 * Adding a name here requires a matching payload definition in `schema.json` and a taxonomy row in
 * the analytics specification.
 */

/** Value sets declared by the product entities; analytics reuses them rather than inventing one. */
export type Tone = "plain" | "warm" | "formal";
export type PauseCause = "owner" | "safety" | "provider";
export type VoiceScope = "shadow" | "friendship";
export type ShadowConsent = "none" | "one_time" | "persistent";
export type ThreadKind = "shadow_shadow" | "owner_shadow";
export type MemoryKind = "preference" | "boundary" | "relationship" | "fact";
export type ActionCategory = "messaging" | "scheduling" | "purchase" | "data_share";
export type ActionStatus =
  | "proposed"
  | "approved"
  | "denied"
  | "executed"
  | "failed"
  | "undone"
  | "cancelled";
export type RiskLevel = "low" | "medium" | "high";
export type Provider = "google" | "microsoft" | "stripe";
export type ReportCategory =
  | "harassment"
  | "impersonation"
  | "sexual"
  | "self_harm"
  | "spam"
  | "privacy";
export type ReportStatus = "open" | "triaged" | "resolved" | "dismissed";
export type PolicyScopeType = "global" | "category" | "relationship" | "group";
export type PolicyActionCategory = "messaging" | "scheduling" | "purchases" | "data_sharing";
export type PolicyDecision = "allow" | "ask" | "block";

export type Platform = "web" | "ios" | "android";

/** Fields common to every event. The app supplies them; core never derives or enriches them. */
export interface TelemetryContext {
  /** Pseudonymous account identifier supplied by the app. Never an email or display name. */
  user_id: string;
  anonymous_id: string;
  session_id: string;
  platform: Platform;
  app_version: string;
  locale: string;
  /** Request identifier when the event belongs to a server round trip. */
  correlation_id?: string;
}

/** Event-specific fields, keyed by the taxonomy event name. */
export interface EventPayloads {
  account_created: { locale: string };
  age_attested: { status: string };
  shadow_created: { tone: Tone };
  profile_completed: { locale: string };
  invite_sent: { status: string };
  friend_request_received: { status: string };
  friend_request_accepted: { shadowConsent: ShadowConsent };
  shadow_consent_granted: { shadowConsent: ShadowConsent };
  thread_opened: { kind: ThreadKind };
  shadow_message_sent: { kind: ThreadKind };
  thread_resolved: { kind: ThreadKind };
  takeover_started: { kind: ThreadKind };
  override_recorded: { category: ActionCategory; riskLevel: RiskLevel };
  action_proposed: { category: ActionCategory; riskLevel: RiskLevel; costCents: number };
  action_approved: { category: ActionCategory; riskLevel: RiskLevel };
  action_denied: { category: ActionCategory; riskLevel: RiskLevel };
  action_executed: { category: ActionCategory; targetService: string; costCents: number };
  action_failed: { category: ActionCategory; status: ActionStatus };
  action_undone: { category: ActionCategory; status: ActionStatus };
  connection_linked: { provider: Provider };
  connection_revoked: { provider: Provider };
  consent_withdrawn: { shadowConsent: ShadowConsent };
  report_submitted: { category: ReportCategory };
  safety_flag_raised: { category: ReportCategory; status: string };
  crisis_resource_shown: { category: ReportCategory };
  report_resolved: { status: ReportStatus };
  policy_rule_changed: {
    actionCategory: PolicyActionCategory;
    decision: PolicyDecision;
    scopeType: PolicyScopeType;
  };
  disclosure_rendered: { kind: string };
  model_call_completed: { status: string; modelVersion: string };
  memory_corrected: { kind: MemoryKind };
  digest_viewed: { digestHour: number };
  admin_case_opened: { status: ReportStatus; category: ReportCategory };
  data_copy_requested: Record<string, never>;
  account_deletion_requested: Record<string, never>;
  thread_paused: { cause: PauseCause };
  thread_resumed: { cause: PauseCause };
  friendship_revoked: Record<string, never>;
  voice_updated: { scope: VoiceScope; tone: Tone };
  intent_received: Record<string, never>;
  thread_proposal_shown: { status: string };
  thread_proposal_confirmed: { status: string };
  thread_proposal_cancelled: { status: string };
  thread_spawned: { kind: ThreadKind };
  thread_outcome_returned: { status: string };
}

export type EventName = keyof EventPayloads;

/**
 * Taxonomy identifier for every event. The `satisfies` clause makes a missing payload or an extra
 * name a compile error, so the registry and the payload map cannot drift apart.
 */
export const EVENT_IDS = Object.freeze({

  account_created: "EVT-001",
  age_attested: "EVT-002",
  shadow_created: "EVT-003",
  profile_completed: "EVT-004",
  invite_sent: "EVT-005",
  friend_request_received: "EVT-006",
  friend_request_accepted: "EVT-007",
  shadow_consent_granted: "EVT-008",
  thread_opened: "EVT-009",
  shadow_message_sent: "EVT-010",
  thread_resolved: "EVT-011",
  takeover_started: "EVT-012",
  override_recorded: "EVT-013",
  action_proposed: "EVT-014",
  action_approved: "EVT-015",
  action_denied: "EVT-016",
  action_executed: "EVT-017",
  action_failed: "EVT-018",
  action_undone: "EVT-019",
  connection_linked: "EVT-020",
  connection_revoked: "EVT-021",
  consent_withdrawn: "EVT-022",
  report_submitted: "EVT-023",
  safety_flag_raised: "EVT-024",
  crisis_resource_shown: "EVT-025",
  report_resolved: "EVT-026",
  policy_rule_changed: "EVT-027",
  disclosure_rendered: "EVT-028",
  model_call_completed: "EVT-029",
  memory_corrected: "EVT-030",
  digest_viewed: "EVT-031",
  admin_case_opened: "EVT-032",
  data_copy_requested: "EVT-033",
  account_deletion_requested: "EVT-034",
  thread_paused: "EVT-035",
  thread_resumed: "EVT-036",
  friendship_revoked: "EVT-037",
  voice_updated: "EVT-038",
  intent_received: "EVT-039",
  thread_proposal_shown: "EVT-040",
  thread_proposal_confirmed: "EVT-041",
  thread_proposal_cancelled: "EVT-042",
  thread_spawned: "EVT-043",
  thread_outcome_returned: "EVT-044",
} as const satisfies Record<EventName, `EVT-${string}`>);

export type EventId = (typeof EVENT_IDS)[EventName];

/**
 * Events whose analytics row is tied to a server response. The taxonomy requires the response's
 * correlation identifier on these, so the dispatcher rejects them rather than minting a substitute.
 */
export const EVENTS_REQUIRING_CORRELATION: ReadonlySet<EventName> = new Set<EventName>([
  "model_call_completed",
  "memory_corrected",
]);

/** The fully formed event handed to the transport. */
export interface TelemetryEvent {
  event_id: string;
  name: EventName;
  occurred_at: string;
  user_id: string;
  anonymous_id: string;
  session_id: string;
  platform: Platform;
  app_version: string;
  locale: string;
  correlation_id?: string;
  payload: EventPayloads[EventName];
}
