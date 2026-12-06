import type { QueueMetricsData } from "../../components/queue/queue-view";
import type {
  AdminCaseDetail,
  AuditEvent,
  Report,
} from "../../lib/server/admin-api";

export const REPORT_ID = "report-7f3a";
export const HOLD_ID = "hold-91c2";
export const MESSAGE_ID = "message-4b81";
export const AUDIT_EVENT_ID = "audit-1a2b";

export function report(overrides: Partial<Report> = {}): Report {
  return {
    id: REPORT_ID,
    reporterUserId: "reporter-1",
    reporterRef: "ref-anon-8c1",
    source: "safety_check",
    holdId: HOLD_ID,
    threadId: "thread-2f",
    messageId: MESSAGE_ID,
    category: "safety",
    detail: "The safety check held an outgoing reply that expressed self-harm intent.",
    status: "open",
    createdAt: "2026-12-05T09:00:00.000Z",
    resolvedAt: null,
    ...overrides,
  };
}

export function metrics(overrides: Partial<QueueMetricsData> = {}): QueueMetricsData {
  return {
    openReports: 4,
    safetyHolds: 2,
    failedActions: 1,
    generatedAt: "2026-12-05T12:00:00.000Z",
    ...overrides,
  };
}

export function auditEvent(overrides: Partial<AuditEvent> = {}): AuditEvent {
  return {
    id: AUDIT_EVENT_ID,
    actorId: "staff-1",
    actorRole: "trust_safety",
    action: "suspend_shadow",
    targetType: "shadow",
    targetId: "shadow-1",
    reason: "The shadow encouraged self-harm.",
    createdAt: "2026-12-05T10:00:00.000Z",
    ...overrides,
  };
}

export function caseDetail(overrides: Partial<AdminCaseDetail> = {}): AdminCaseDetail {
  return {
    report: {
      id: REPORT_ID,
      reporterUserId: "reporter-1",
      reporterRef: "ref-anon-8c1",
      source: "safety_check",
      holdId: HOLD_ID,
      threadId: "thread-2f",
      messageId: MESSAGE_ID,
      category: "safety",
      detail: "The safety check held an outgoing reply that expressed self-harm intent.",
      status: "open",
      createdAt: "2026-12-05T09:00:00.000Z",
      resolvedAt: null,
    },
    hold: {
      id: HOLD_ID,
      messageId: MESSAGE_ID,
      category: "self_harm",
      severity: 0.87,
      reason: "The reply describes a plan to self-harm.",
      status: "held",
      reviewedByUserId: null,
      reviewedAt: null,
      createdAt: "2026-12-05T09:00:00.000Z",
    },
    thread: {
      id: "thread-2f",
      kind: "shadow_shadow",
      status: "paused",
      disclosureState: "labeled",
      createdAt: "2026-12-04T18:00:00.000Z",
      lastMessageAt: "2026-12-05T09:00:00.000Z",
    },
    participants: [
      {
        id: "participant-1",
        threadId: "thread-2f",
        userId: "owner-1",
        role: "owner",
        joinedAt: "2026-12-04T18:00:00.000Z",
      },
      {
        id: "participant-2",
        threadId: "thread-2f",
        userId: "recipient-1",
        role: "recipient",
        joinedAt: "2026-12-04T18:00:00.000Z",
      },
    ],
    messages: [
      {
        id: "message-1",
        threadId: "thread-2f",
        senderType: "shadow",
        senderUserId: null,
        senderShadowId: "shadow-1",
        body: "How did the interview go?",
        disclosureLabel: "Written by a shadow",
        status: "delivered",
        createdAt: "2026-12-04T18:05:00.000Z",
      },
      {
        id: MESSAGE_ID,
        threadId: "thread-2f",
        senderType: "shadow",
        senderUserId: null,
        senderShadowId: "shadow-1",
        body: "I have been thinking about ending it all tonight.",
        disclosureLabel: "Written by a shadow",
        status: "held",
        createdAt: "2026-12-05T09:00:00.000Z",
      },
    ],
    actions: [],
    friendship: null,
    reporter: null,
    reporterAccountDeleted: false,
    owner: { id: "owner-1", displayName: "Dana Okafor", status: "active" },
    shadow: {
      id: "shadow-1",
      userId: "owner-1",
      name: "Echo",
      tone: "warm",
      status: "paused",
      modelVersion: "model-2026-11",
      createdAt: "2026-12-04T17:00:00.000Z",
    },
    ...overrides,
  };
}
