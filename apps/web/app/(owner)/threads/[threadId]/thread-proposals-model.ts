/**
 * Projection for the owner-shadow hub inside Screen 8 (FEAT-004, Flow 12).
 *
 * The contract returns each thread proposal with the friend, the live consent state, and the
 * policy gate. A confirmed proposal carries the thread it opened; the owner's pending approvals are
 * matched to those spawned threads so the conversation can surface the decision. The screen
 * renders the model below and never reads a raw contract shape.
 */
import type { components } from "../../../../lib/api";
import type { PauseCause } from "../../../../lib/threads/pause";

export type ThreadProposalCard = components["schemas"]["ThreadProposalCard"];
export type ApprovalListItem = components["schemas"]["ApprovalListItem"];
export type FriendshipConsent = components["schemas"]["shadowConsent"];
export type Action = components["schemas"]["Action"];
export type Approval = components["schemas"]["Approval"];

/** The spawned thread as the card reads it; the thread's message list is not part of this view. */
export interface SpawnedThreadView {
  readonly id: string;
  readonly status: "active" | "paused" | "closed";
  readonly lastMessageAt: string;
  readonly pauseCauses: readonly PauseCause[];
}

/** One proposal the owner decides on, or one spawned thread the card reports. */
export interface ProposalView {
  readonly id: string;
  readonly recipientName: string;
  readonly consent: FriendshipConsent;
  readonly draftBody: string;
  readonly policyBlocked: boolean;
  readonly policyReason: string | null;
  readonly createdAt: string;
  /** The proposal was confirmed, so a missing thread is a status read failure, not a draft. */
  readonly confirmed: boolean;
  /** The owner cancelled the proposal, so the conversation reports that nothing was sent. */
  readonly cancelled: boolean;
  readonly spawned: SpawnedThreadView | null;
}

/** The approval a spawned thread carries, with the action it would run. */
export interface SpawnedApprovalView {
  readonly proposalId: string;
  readonly threadId: string;
  readonly friendName: string;
  readonly approval: Pick<Approval, "id" | "status" | "expiresAt">;
  readonly action: Pick<Action, "description" | "category" | "costCents" | "riskLevel">;
}

/**
 * The proposals the hub reads, newest first. The newest cancelled proposal is kept so the
 * conversation can say nothing was sent; a card without a friend is dropped rather than shown
 * nameless.
 */
export function proposalViews(
  cards: readonly ThreadProposalCard[] | undefined,
): ProposalView[] {
  if (cards === undefined) return [];
  return cards
    .filter((card) => card.recipient.displayName.length > 0)
    .map((card) => ({
      id: card.proposal.id,
      recipientName: card.recipient.displayName,
      consent: card.shadowConsent,
      draftBody: card.proposal.draftBody,
      policyBlocked: card.policyBlocked,
      policyReason:
        card.policyReason === undefined || card.policyReason.length === 0
          ? null
          : card.policyReason,
      createdAt: card.proposal.createdAt,
      confirmed: card.proposal.status === "confirmed",
      cancelled: card.proposal.status === "cancelled",
      spawned:
        card.proposal.status === "confirmed" && card.thread !== undefined
          ? {
              id: card.thread.id,
              status: card.thread.status,
              lastMessageAt: card.thread.lastMessageAt,
              pauseCauses: [...card.thread.pauseCauses],
            }
          : null,
    }))
    .sort((first, second) => {
      const byTime = Date.parse(second.createdAt) - Date.parse(first.createdAt);
      return Number.isFinite(byTime) && byTime !== 0
        ? byTime
        : second.id.localeCompare(first.id);
    });
}

/**
 * The latest approval for each spawned thread, newest first. An approval that is not pending is
 * still surfaced so the card can report a decision made in the spawned thread (Screen 8 →
 * Approval card, Decided elsewhere).
 */
export function spawnedApprovalViews(
  proposals: readonly ProposalView[],
  approvals: readonly ApprovalListItem[],
): SpawnedApprovalView[] {
  const newestByThread = new Map<string, ApprovalListItem>();
  for (const item of approvals) {
    const threadId = item.action.threadId;
    const seen = newestByThread.get(threadId);
    if (
      seen === undefined ||
      Date.parse(item.approval.createdAt) > Date.parse(seen.approval.createdAt)
    ) {
      newestByThread.set(threadId, item);
    }
  }

  return proposals
    .filter(
      (proposal): proposal is ProposalView & { spawned: SpawnedThreadView } =>
        proposal.spawned !== null,
    )
    .flatMap((proposal) => {
      const item = newestByThread.get(proposal.spawned.id);
      if (item === undefined) return [];
      return [
        {
          proposalId: proposal.id,
          threadId: proposal.spawned.id,
          friendName: proposal.recipientName,
          approval: {
            id: item.approval.id,
            status: item.approval.status,
            expiresAt: item.approval.expiresAt,
          },
          action: {
            description: item.action.description,
            category: item.action.category,
            costCents: item.action.costCents,
            riskLevel: item.action.riskLevel,
          },
        },
      ];
    });
}
