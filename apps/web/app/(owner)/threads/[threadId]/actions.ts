"use server";

/**
 * Server actions for Screen 8 (FEAT-004, FEAT-007, FEAT-009, FEAT-010, FEAT-011; C-001).
 *
 * Every mutation validates the session and the payload on the server, calls the generated C-001
 * client, and returns a typed result the screen maps to a state. Product failures keep their typed
 * code and correlation identifier; provider text never crosses this boundary.
 */
import { revalidatePath } from "next/cache";

import {
  createC001Client,
  resolveApiBaseUrl,
  type ApiFailure,
  type ApiResult,
  type C001Client,
} from "../../../../lib/api";
import { getSessionApi } from "../../../../lib/api/server";
import { refreshSessionTokens } from "../../../../lib/auth/refresh";
import { writeSession } from "../../../../lib/auth/session";
import { isAccessTokenExpired } from "../../../../lib/auth/session-cookie";

import { readApprovalDecision } from "./thread-projection";
import type {
  ActionResult,
  ApprovalActionEdits,
  ApprovalDecision,
  Block,
  Friendship,
  Message,
  Report,
  ShadowMemory,
  Thread,
  ThreadDetail,
  ThreadProposal,
  ThreadProposalSendResult,
  ThreadStatus,
  UserReportCategory,
} from "./thread-types";

const REPORT_CATEGORIES: readonly UserReportCategory[] = [
  "harassment",
  "impersonation",
  "sexual",
  "self_harm",
  "spam",
  "privacy",
];

function safeFailure(failure: ApiFailure): ActionResult<never> {
  return {
    ok: false,
    failure: {
      code: failure.code,
      status: failure.status,
      ...(failure.correlationId === undefined ? {} : { correlationId: failure.correlationId }),
    },
  };
}

function invalid(): ActionResult<never> {
  return { ok: false, failure: { code: "validation", status: 422 } };
}

function signedOut(): ActionResult<never> {
  return { ok: false, failure: { code: "unauthenticated", status: 401 } };
}

function revalidateThread(threadId: string): void {
  revalidatePath(`/threads/${threadId}`);
  revalidatePath("/threads");
  revalidatePath("/home");
}

/** A memory write changes Shadow Memory and the Home card as well as this thread (FEAT-002). */
function revalidateMemory(threadId: string): void {
  revalidateThread(threadId);
  revalidatePath("/settings/memory");
}

/**
 * Runs one C-001 operation with the session bearer. A request rejected because the access token
 * expired is rotated once and replayed, because a server action cannot be redirected by middleware
 * without dropping its body (NFR-019).
 */
async function callWithSession<T>(
  run: (client: C001Client) => Promise<ApiResult<T>>,
): Promise<ActionResult<T>> {
  const api = await getSessionApi();
  if (api === null) return signedOut();

  let result: ApiResult<T>;
  try {
    result = await run(api.client);
  } catch {
    return { ok: false, failure: { code: "network", status: 0 } };
  }

  if (!result.ok && result.failure.code === "unauthenticated" && isAccessTokenExpired(api.session)) {
    const outcome = await refreshSessionTokens(api.session);
    if (outcome.status === "refreshed") {
      await writeSession(outcome.session);
      const refreshed = createC001Client({
        baseUrl: resolveApiBaseUrl(),
        accessToken: outcome.session.accessToken,
      });
      try {
        result = await run(refreshed);
      } catch {
        return { ok: false, failure: { code: "network", status: 0 } };
      }
    } else if (outcome.status === "rejected") {
      return signedOut();
    }
  }

  if (result.ok) return { ok: true, data: result.data };
  return safeFailure(result.failure);
}

function validThreadId(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0;
}

export interface SendThreadMessageInput {
  threadId: string;
  body: string;
  idempotencyKey: string;
}

/** Sends the owner's message; the idempotency key makes an offline replay safe (C-001). */
export async function sendThreadMessage(
  input: SendThreadMessageInput,
): Promise<ActionResult<{ message: Message; hold?: unknown }>> {
  const body = typeof input.body === "string" ? input.body.trim() : "";
  if (!validThreadId(input.threadId) || body.length === 0 || body.length > 4000) return invalid();
  if (typeof input.idempotencyKey !== "string" || input.idempotencyKey.length === 0) return invalid();

  const result = await callWithSession((client) =>
    client.call("createMessage", {
      path: { threadId: input.threadId },
      body: { body },
      idempotencyKey: input.idempotencyKey,
    }),
  );
  if (result.ok) revalidateThread(input.threadId);
  return result;
}

const PROPOSAL_MAX_LENGTH = 4000;

/** The proposal actions change the hub, Conversations, and Home as well as this thread (FEAT-004). */
function revalidateProposal(threadId: string): void {
  revalidateThread(threadId);
  revalidatePath("/threads");
  revalidatePath("/home");
}

/**
 * Sends a thread proposal (C-001 `sendThreadProposal`, Screen 8 → Thread proposal card, Send;
 * Flow 12 step 6). The gateway re-checks consent, blocks, and policy; a refused send leaves the
 * proposal proposed and returns its typed conflict.
 */
export async function sendThreadProposal(input: {
  threadId: string;
  proposalId: string;
}): Promise<ActionResult<ThreadProposalSendResult>> {
  if (!validThreadId(input.threadId) || !validThreadId(input.proposalId)) return invalid();

  const result = await callWithSession((client) =>
    client.call("sendThreadProposal", {
      path: { threadProposalId: input.proposalId },
    }),
  );
  if (!result.ok) return result;

  revalidateProposal(input.threadId);
  revalidatePath(`/threads/${result.data.thread.id}`);
  return result;
}

/**
 * Edits a proposal's draft before it is sent (C-001 `updateThreadProposal`, Screen 8 → Proposal
 * draft editor). A decided proposal is refused with 409 and the card reports it.
 */
export async function saveThreadProposalDraft(input: {
  threadId: string;
  proposalId: string;
  draftBody: string;
}): Promise<ActionResult<ThreadProposal>> {
  if (!validThreadId(input.threadId) || !validThreadId(input.proposalId)) return invalid();
  const draftBody = typeof input.draftBody === "string" ? input.draftBody.trim() : "";
  if (draftBody.length === 0 || draftBody.length > PROPOSAL_MAX_LENGTH) return invalid();

  const result = await callWithSession((client) =>
    client.call("updateThreadProposal", {
      path: { threadProposalId: input.proposalId },
      body: { draftBody },
    }),
  );
  if (result.ok) revalidateProposal(input.threadId);
  return result;
}

/**
 * Cancels a proposal without opening a thread (C-001 `cancelThreadProposal`, Screen 8 → Cancel
 * proposal, Flow 12 alternate path C).
 */
export async function cancelThreadProposal(input: {
  threadId: string;
  proposalId: string;
}): Promise<ActionResult<ThreadProposal>> {
  if (!validThreadId(input.threadId) || !validThreadId(input.proposalId)) return invalid();

  const result = await callWithSession((client) =>
    client.call("cancelThreadProposal", {
      path: { threadProposalId: input.proposalId },
    }),
  );
  if (result.ok) revalidateProposal(input.threadId);
  return result;
}

/** Pauses or resumes delivery for a thread (FEAT-004, C-001 PATCH /v1/threads/{threadId}). */
export async function setThreadPaused(input: {
  threadId: string;
  paused: boolean;
}): Promise<ActionResult<Thread>> {
  if (!validThreadId(input.threadId)) return invalid();
  const status: ThreadStatus = input.paused ? "paused" : "active";

  const result = await callWithSession((client) =>
    client.call("updateThread", {
      path: { threadId: input.threadId },
      body: { status },
    }),
  );
  if (result.ok) revalidateThread(input.threadId);
  return result;
}

/** Records the owner's takeover; the shadow stops sending (FEAT-004). */
export async function takeOverThread(input: {
  threadId: string;
}): Promise<ActionResult<ThreadDetail>> {
  if (!validThreadId(input.threadId)) return invalid();

  const result = await callWithSession((client) =>
    client.call("takeOverThread", { path: { threadId: input.threadId } }),
  );
  if (result.ok) revalidateThread(input.threadId);
  return result;
}

/**
 * Validates the owner's edit against the Action fields C-001 revision 5 exposes: plan text and
 * amount. Returns undefined when no edit was supplied, null when the edit is malformed.
 */
function normalizeEdits(
  edits: ApprovalActionEdits | undefined,
): ApprovalActionEdits | null | undefined {
  if (edits === undefined) return undefined;

  const normalized: ApprovalActionEdits = {};
  if (edits.description !== undefined) {
    if (typeof edits.description !== "string") return null;
    const description = edits.description.trim();
    if (description.length === 0 || description.length > 500) return null;
    normalized.description = description;
  }
  if (edits.costCents !== undefined) {
    if (
      typeof edits.costCents !== "number" ||
      !Number.isInteger(edits.costCents) ||
      edits.costCents < 0
    ) {
      return null;
    }
    normalized.costCents = edits.costCents;
  }
  if (normalized.description === undefined && normalized.costCents === undefined) return null;
  return normalized;
}

/**
 * Approves, edits, or denies a pending action approval (FEAT-007; C-001 revision 5). An approved
 * decision may carry `edits` for the action's plan text or amount; a denied decision never does.
 */
export async function decideThreadApproval(input: {
  threadId: string;
  approvalId: string;
  status: "approved" | "denied";
  idempotencyKey: string;
  edits?: ApprovalActionEdits;
}): Promise<ActionResult<ApprovalDecision>> {
  if (!validThreadId(input.threadId) || typeof input.approvalId !== "string") return invalid();
  if (input.approvalId.length === 0 || typeof input.idempotencyKey !== "string") return invalid();
  if (input.idempotencyKey.length === 0) return invalid();
  if (input.status !== "approved" && input.status !== "denied") return invalid();
  if (input.status === "denied" && input.edits !== undefined) return invalid();

  const edits = normalizeEdits(input.edits);
  if (edits === null) return invalid();

  // The generated client predates the `edits` envelope, so the body is kept in a named variable of
  // the wider type: it is structurally the generated request body plus the revision-5 field.
  const body: { status: "approved" | "denied"; edits?: ApprovalActionEdits } =
    edits === undefined ? { status: input.status } : { status: input.status, edits };

  const result = await callWithSession((client) =>
    client.call("decideApproval", {
      path: { approvalId: input.approvalId },
      body,
      idempotencyKey: input.idempotencyKey,
    }),
  );
  if (!result.ok) return result;

  const decision = readApprovalDecision(result.data);
  if (decision === null) {
    return { ok: false, failure: { code: "unexpected", status: 502 } };
  }
  revalidateThread(input.threadId);
  return { ok: true, data: decision };
}

/** Files an abuse report against a thread, optionally naming one message (FEAT-010). */
export async function submitThreadReport(input: {
  threadId: string;
  messageId?: string;
  category: UserReportCategory;
  detail: string;
}): Promise<ActionResult<Report>> {
  const detail = typeof input.detail === "string" ? input.detail.trim() : "";
  if (!validThreadId(input.threadId)) return invalid();
  if (!REPORT_CATEGORIES.includes(input.category)) return invalid();
  if (detail.length === 0 || detail.length > 2000) return invalid();

  const result = await callWithSession((client) =>
    client.call("createReport", {
      body: {
        threadId: input.threadId,
        category: input.category,
        detail,
        ...(input.messageId === undefined ? {} : { messageId: input.messageId }),
      },
    }),
  );
  if (result.ok) revalidateThread(input.threadId);
  return result;
}

/** Withdraws shadow consent for the friendship behind this thread (FEAT-010). */
export async function withdrawThreadConsent(input: {
  threadId: string;
  friendshipId: string;
}): Promise<ActionResult<Friendship>> {
  if (!validThreadId(input.threadId) || input.friendshipId.length === 0) return invalid();

  const result = await callWithSession((client) =>
    client.call("updateFriendship", {
      path: { friendshipId: input.friendshipId },
      body: { shadowConsent: "none" },
    }),
  );
  if (result.ok) revalidateThread(input.threadId);
  return result;
}

/**
 * Blocks the other person from this thread (FEAT-010, Screen 8 → Block confirmation). The gateway
 * discards their new requests and clears consent; the thread stays readable but becomes read-only.
 */
export async function blockThreadPerson(input: {
  threadId: string;
  blockedUserId: string;
}): Promise<ActionResult<Block>> {
  if (!validThreadId(input.threadId) || !validThreadId(input.blockedUserId)) return invalid();

  const result = await callWithSession((client) =>
    client.call("createBlock", { body: { blockedUserId: input.blockedUserId } }),
  );
  if (!result.ok) return result;

  revalidateThread(input.threadId);
  revalidatePath("/friends");
  return result;
}

/**
 * Removes the viewer's block (FEAT-010, Screen 8 → Unblock). The friendship returns with consent
 * none, so the thread stays read-only until consent is granted again.
 */
export async function unblockThreadPerson(input: {
  threadId: string;
  blockId: string;
}): Promise<ActionResult<null>> {
  if (!validThreadId(input.threadId) || !validThreadId(input.blockId)) return invalid();

  const result = await callWithSession((client) =>
    client.call("deleteBlock", { path: { blockId: input.blockId } }),
  );
  if (!result.ok) return result;

  revalidateThread(input.threadId);
  revalidatePath("/friends");
  return { ok: true, data: null };
}

const MEMORY_MAX_LENGTH = 500;

function memoryBody(content: string): string | null {
  const trimmed = content.trim();
  if (trimmed.length === 0 || trimmed.length > MEMORY_MAX_LENGTH) return null;
  return trimmed;
}

/**
 * Confirms a proposed memory from the thread (C-001 `updateShadowMemory`, Screen 8 → Confirm
 * memory). The statement becomes active and the shadow may cite it in later replies.
 */
export async function confirmThreadMemory(input: {
  threadId: string;
  memoryId: string;
}): Promise<ActionResult<ShadowMemory>> {
  if (!validThreadId(input.threadId) || !validThreadId(input.memoryId)) return invalid();

  const result = await callWithSession((client) =>
    client.call("updateShadowMemory", {
      path: { memoryId: input.memoryId },
      body: { status: "active" },
    }),
  );
  if (result.ok) revalidateMemory(input.threadId);
  return result;
}

/**
 * Saves an edited statement and activates it (C-001 `updateShadowMemory`, Screen 8 → Memory
 * proposal editor; Flow 7 alternate path B). The server records the prior text as corrected.
 */
export async function saveThreadMemory(input: {
  threadId: string;
  memoryId: string;
  content: string;
}): Promise<ActionResult<ShadowMemory>> {
  if (!validThreadId(input.threadId) || !validThreadId(input.memoryId)) return invalid();
  const content = memoryBody(input.content);
  if (content === null) return invalid();

  const result = await callWithSession((client) =>
    client.call("updateShadowMemory", {
      path: { memoryId: input.memoryId },
      body: { content, status: "active" },
    }),
  );
  if (result.ok) revalidateMemory(input.threadId);
  return result;
}

/**
 * Dismisses a proposal (C-001 `updateShadowMemory`, Screen 8 → Dismiss memory). The memory is
 * marked deleted, so it is never cited and leaves retrieval immediately.
 */
export async function dismissThreadMemory(input: {
  threadId: string;
  memoryId: string;
}): Promise<ActionResult<ShadowMemory>> {
  if (!validThreadId(input.threadId) || !validThreadId(input.memoryId)) return invalid();

  const result = await callWithSession((client) =>
    client.call("updateShadowMemory", {
      path: { memoryId: input.memoryId },
      body: { status: "deleted" },
    }),
  );
  if (result.ok) revalidateMemory(input.threadId);
  return result;
}
