import type { components } from "../../lib/api/schema";
import type { PauseCause } from "../../lib/threads/pause";

/** The list item with the C-001 revision 14 pause fields the generated client is missing. */
export type ThreadListItem = Omit<components["schemas"]["ThreadListItem"], "thread"> & {
  thread: components["schemas"]["Thread"] & {
    pauseCauses?: readonly PauseCause[];
    pausedByUserId?: string | null;
    pausedAt?: string | null;
  };
};
export type ApprovalListItem = components["schemas"]["ApprovalListItem"];
export type UserView = components["schemas"]["UserView"];

const CREATED_AT = "2026-11-01T09:00:00.000Z";

export type PendingDecision = NonNullable<ThreadListItem["pendingDecision"]>;

export interface ThreadFixtureOptions {
  name?: string;
  status?: "active" | "paused" | "closed";
  kind?: "shadow_shadow" | "owner_shadow";
  waitingForOwner?: boolean;
  pendingDecision?: ThreadListItem["pendingDecision"];
  body?: string;
  pauseCauses?: readonly PauseCause[];
  pausedByUserId?: string | null;
  pausedAt?: string | null;
}

export interface PendingDecisionOptions {
  category?: PendingDecision["actionCategory"];
  costCents?: number;
  currency?: string;
}

/**
 * A ThreadListItem pending decision (C-001 revision 13). A purchase keeps its currency and a
 * zero-cost action omits it, as the contract states.
 */
export function pendingDecision(
  approvalId: string,
  expiresAt: string,
  description: string,
  options: PendingDecisionOptions = {},
): PendingDecision {
  const costCents = options.costCents ?? 1_200;
  const currency = options.currency ?? (costCents > 0 ? "USD" : undefined);
  return {
    approvalId,
    actionDescription: description,
    actionCategory: options.category ?? "purchase",
    costCents,
    ...(currency === undefined ? {} : { currency }),
    expiresAt,
  };
}

/** A complete ThreadListItem so a view test never invents a partial contract shape. */
export function threadItem(
  id: string,
  lastMessageAt: string,
  options: ThreadFixtureOptions = {},
): ThreadListItem {
  const name = options.name ?? "Ravi Menon";
  const decision = options.pendingDecision ?? null;
  return {
    thread: {
      id,
      kind: options.kind ?? "shadow_shadow",
      status: options.status ?? "active",
      pauseCauses:
        options.pauseCauses ??
        (options.status === "paused" ? ["safety"] : []),
      pausedByUserId: options.pausedByUserId ?? null,
      pausedAt: options.pausedAt ?? null,
      disclosureState: "labeled",
      createdAt: CREATED_AT,
      lastMessageAt,
    },
    counterpart: { id: `user-${id}`, displayName: name },
    lastMessage: {
      message: {
        id: `message-${id}`,
        threadId: id,
        senderType: "shadow",
        senderShadowId: "shadow-1",
        body: options.body ?? "Saturday at ten works for both of us.",
        disclosureLabel: "Dana's shadow",
        status: "delivered",
        createdAt: lastMessageAt,
      },
    },
    waitingForOwner: options.waitingForOwner ?? decision !== null,
    pendingDecision: decision,
  };
}

export function approvalItem(
  id: string,
  expiresAt: string,
  threadId: string,
  description: string,
): ApprovalListItem {
  return {
    approval: {
      id,
      actionId: `action-${id}`,
      ownerUserId: "user-owner",
      status: "pending",
      createdAt: "2026-12-05T08:00:00.000Z",
      expiresAt,
    },
    action: {
      id: `action-${id}`,
      threadId,
      actorShadowId: "shadow-1",
      ownerUserId: "user-owner",
      category: "purchase",
      targetService: "email",
      description,
      parameters: {
        merchant: "The Corner Table",
        amountCents: 1_200,
        currency: "USD",
      },
      riskLevel: "medium",
      status: "proposed",
      reversible: false,
      costCents: 1_200,
      versions: [
        {
          versionNumber: 1,
          source: "proposed",
          description,
          parameters: {
            merchant: "The Corner Table",
            amountCents: 1_200,
            currency: "USD",
          },
          costCents: 1_200,
          createdAt: "2026-12-05T08:00:00.000Z",
        },
      ],
      createdAt: "2026-12-05T08:00:00.000Z",
    },
  };
}

export function user(email = "dana@example.com"): UserView {
  return {
    id: "user-owner",
    displayName: "Dana Whitfield",
    email,
    locale: "en-US",
    timeZone: "Etc/UTC",
    role: "user",
    status: "active",
    createdAt: CREATED_AT,
  };
}
