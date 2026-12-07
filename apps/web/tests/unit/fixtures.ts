import type { components } from "../../lib/api/schema";

export type ThreadListItem = components["schemas"]["ThreadListItem"];
export type ApprovalListItem = components["schemas"]["ApprovalListItem"];
export type UserView = components["schemas"]["UserView"];

const CREATED_AT = "2026-11-01T09:00:00.000Z";

export interface ThreadFixtureOptions {
  name?: string;
  status?: "active" | "paused" | "closed";
  kind?: "shadow_shadow" | "owner_shadow";
  waitingForOwner?: boolean;
  body?: string;
}

/** A complete ThreadListItem so a view test never invents a partial contract shape. */
export function threadItem(
  id: string,
  lastMessageAt: string,
  options: ThreadFixtureOptions = {},
): ThreadListItem {
  const name = options.name ?? "Ravi Menon";
  return {
    thread: {
      id,
      kind: options.kind ?? "shadow_shadow",
      status: options.status ?? "active",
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
    waitingForOwner: options.waitingForOwner ?? false,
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
