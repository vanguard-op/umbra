import { describe, expect, it } from "vitest";
// Taxonomy coverage for EVT-001 through EVT-044 in the analytics specification.
import { createTelemetryDispatcher } from "../../src/telemetry/index.js";
import {
  EVENT_IDS,
  type EventName,
  type EventPayloads,
  type TelemetryContext,
  type TelemetryEvent,
} from "../../src/telemetry/events.js";
import telemetrySchema from "../../src/telemetry/schema.json" with { type: "json" };

const context: TelemetryContext = {
  user_id: "user_opaque_1",
  anonymous_id: "anon_1",
  session_id: "session_1",
  platform: "web",
  app_version: "0.1.0",
  locale: "en-US",
  correlation_id: "corr_1",
};

const samplePayloads: { [K in EventName]: EventPayloads[K] } = {
  account_created: { locale: "en-US" },
  age_attested: { status: "attested" },
  shadow_created: { tone: "warm" },
  profile_completed: { locale: "en-US" },
  invite_sent: { status: "sent" },
  friend_request_received: { status: "opened" },
  friend_request_accepted: { shadowConsent: "persistent" },
  shadow_consent_granted: { shadowConsent: "one_time" },
  thread_opened: { kind: "owner_shadow" },
  shadow_message_sent: { kind: "shadow_shadow" },
  thread_resolved: { kind: "owner_shadow" },
  takeover_started: { kind: "owner_shadow" },
  override_recorded: { category: "messaging", riskLevel: "high" },
  action_proposed: { category: "scheduling", riskLevel: "medium", costCents: 0 },
  action_approved: { category: "purchase", riskLevel: "low" },
  action_denied: { category: "data_share", riskLevel: "low" },
  action_executed: { category: "scheduling", targetService: "google_calendar", costCents: 1200 },
  action_failed: { category: "messaging", status: "failed" },
  action_undone: { category: "purchase", status: "undone" },
  connection_linked: { provider: "google" },
  connection_revoked: { provider: "microsoft" },
  consent_withdrawn: { shadowConsent: "none" },
  report_submitted: { category: "harassment" },
  safety_flag_raised: { category: "self_harm", status: "held" },
  crisis_resource_shown: { category: "self_harm" },
  report_resolved: { status: "resolved" },
  policy_rule_changed: {
    actionCategory: "purchases",
    decision: "ask",
    scopeType: "global",
  },
  disclosure_rendered: { kind: "labeled" },
  model_call_completed: { status: "success", modelVersion: "model-1" },
  memory_corrected: { kind: "preference" },
  digest_viewed: { digestHour: 9 },
  admin_case_opened: { status: "open", category: "spam" },
  data_copy_requested: {},
  account_deletion_requested: {},
  thread_paused: { cause: "owner" },
  thread_resumed: { cause: "safety" },
  friendship_revoked: {},
  voice_updated: { scope: "friendship", tone: "warm" },
  intent_received: {},
  thread_proposal_shown: { status: "proposed" },
  thread_proposal_confirmed: { status: "confirmed" },
  thread_proposal_cancelled: { status: "cancelled" },
  thread_spawned: { kind: "shadow_shadow" },
  thread_outcome_returned: { status: "active" },
};

describe("telemetry taxonomy", () => {
  it("registers EVT-001 through EVT-044 exactly once and in order", () => {
    expect(Object.values(EVENT_IDS)).toEqual(
      Array.from({ length: 44 }, (_, index) => `EVT-${String(index + 1).padStart(3, "0")}`),
    );
  });

  it("has one schema payload branch per registered event", () => {
    const schema = telemetrySchema as {
      properties: { name: { enum: string[] } };
      allOf: Array<{ if?: { properties?: { name?: { const?: string } } } }>;
    };
    const branchNames = schema.allOf
      .map((rule) => rule.if?.properties?.name?.const)
      .filter((name): name is string => name !== undefined);

    expect(schema.properties.name.enum).toEqual(Object.keys(EVENT_IDS));
    expect(branchNames.sort()).toEqual(Object.keys(EVENT_IDS).sort());
  });

  it("accepts every declared event through the schema", async () => {
    const sent: TelemetryEvent[] = [];
    const dispatcher = createTelemetryDispatcher({
      transport: {
        send: (event) => {
          sent.push(event);
        },
      },
      clock: () => new Date("2026-01-02T03:04:05.678Z"),
      idFactory: () => "evt_1",
      consent: true,
    });

    const names = Object.keys(samplePayloads) as EventName[];
    for (const name of names) {
      const result = dispatcher.dispatch(name, samplePayloads[name] as EventPayloads[EventName], context);
      expect(result.status, `${name} was rejected`).toBe("queued");
    }
    await dispatcher.flush();

    expect(sent.map((event) => event.name)).toEqual(names);
  });

  it("rejects a 033-038 payload whose keys drift from the schema", () => {
    const dispatcher = createTelemetryDispatcher({
      transport: { send: () => {} },
      clock: () => new Date("2026-01-02T03:04:05.678Z"),
      idFactory: () => "evt_1",
      consent: true,
    });
    const drifted: Array<[EventName, unknown]> = [
      ["data_copy_requested", { cause: "owner" }],
      ["account_deletion_requested", { scope: "shadow" }],
      ["thread_paused", {}],
      ["thread_resumed", { cause: "owner", tone: "warm" }],
      ["friendship_revoked", { cause: "owner" }],
      ["voice_updated", { scope: "friendship" }],
    ];

    for (const [name, payload] of drifted) {
      const result = dispatcher.dispatch(
        name,
        payload as EventPayloads[EventName],
        context,
      );
      expect(result, `${name} accepted a drifted payload`).toMatchObject({
        status: "rejected",
        reason: "invalid_payload",
      });
    }
  });

  it("rejects a 039-044 payload whose keys drift from the schema", () => {
    const dispatcher = createTelemetryDispatcher({
      transport: { send: () => {} },
      clock: () => new Date("2026-01-02T03:04:05.678Z"),
      idFactory: () => "evt_1",
      consent: true,
    });
    const drifted: Array<[EventName, unknown]> = [
      ["intent_received", { status: "proposed" }],
      ["thread_proposal_shown", {}],
      ["thread_proposal_confirmed", { status: "confirmed", kind: "shadow_shadow" }],
      ["thread_proposal_cancelled", { kind: "shadow_shadow" }],
      ["thread_spawned", { status: "active" }],
      ["thread_outcome_returned", { kind: "owner_shadow" }],
    ];

    for (const [name, payload] of drifted) {
      const result = dispatcher.dispatch(
        name,
        payload as EventPayloads[EventName],
        context,
      );
      expect(result, `${name} accepted a drifted payload`).toMatchObject({
        status: "rejected",
        reason: "invalid_payload",
      });
    }
  });
});
