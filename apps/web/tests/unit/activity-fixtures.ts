import type {
  ActionRecord,
  ActionVersion,
  Approval as ApprovalRecord,
} from "../../app/(owner)/activity/format";

export type { ActionRecord, ActionVersion, ApprovalRecord };

const CREATED_AT = "2026-12-06T08:00:00.000Z";

const PURCHASE = {
  merchant: "The Corner Table",
  amountCents: 1_200,
  currency: "USD",
} as const;

/** One immutable plan snapshot, so a version-history test never invents the contract shape. */
export function actionVersion(
  overrides: Partial<ActionVersion> = {},
): ActionVersion {
  return {
    versionNumber: 1,
    source: "proposed",
    description: "Book the corner table for four.",
    parameters: PURCHASE,
    costCents: 1_200,
    createdAt: CREATED_AT,
    ...overrides,
  };
}

/** A complete Action entity so a view test never invents a partial contract shape. */
export function actionRecord(overrides: Partial<ActionRecord> = {}): ActionRecord {
  const description = overrides.description ?? "Book the corner table for four.";
  return {
    id: "action-1",
    threadId: "thread-1",
    actorShadowId: "shadow-1",
    ownerUserId: "user-owner",
    category: "purchase",
    targetService: "email",
    description,
    parameters: PURCHASE,
    riskLevel: "medium",
    status: "executed",
    reversible: true,
    costCents: 1_200,
    externalReference: "provider-123",
    versions: [actionVersion({ description })],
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
