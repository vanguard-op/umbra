import type { components } from "../../lib/api/schema";

export type ActionRecord = components["schemas"]["Action"];
export type ApprovalRecord = components["schemas"]["Approval"];

const CREATED_AT = "2026-12-06T08:00:00.000Z";

/** A complete Action entity so a view test never invents a partial contract shape. */
export function actionRecord(overrides: Partial<ActionRecord> = {}): ActionRecord {
  return {
    id: "action-1",
    threadId: "thread-1",
    actorShadowId: "shadow-1",
    ownerUserId: "user-owner",
    category: "purchase",
    targetService: "email",
    description: "Book the corner table for four.",
    riskLevel: "medium",
    status: "executed",
    reversible: true,
    costCents: 1_200,
    externalReference: "provider-123",
    createdAt: CREATED_AT,
    executedAt: "2026-12-06T09:30:00.000Z",
    ...overrides,
  };
}

export function approvalRecord(overrides: Partial<ApprovalRecord> = {}): ApprovalRecord {
  return {
    id: "approval-1",
    actionId: "action-1",
    ownerUserId: "user-owner",
    status: "approved",
    note: "Looks right.",
    createdAt: "2026-12-06T08:05:00.000Z",
    expiresAt: "2026-12-07T08:05:00.000Z",
    decidedAt: "2026-12-06T08:30:00.000Z",
    ...overrides,
  };
}
