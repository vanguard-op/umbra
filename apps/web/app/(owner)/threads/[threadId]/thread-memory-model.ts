/**
 * Screen 8's memory-proposal projection (FEAT-002, Flow 7).
 *
 * Every memory state under the latest reply is driven by that reply's
 * Message.memoryOutcome (C-001 revision 15): proposed shows the card,
 * nothing_extracted shows the quiet not-saved note, limited shows the
 * profile-only notice, and null shows neither. The memory list supplies the
 * proposal's content only and is never read as an outcome.
 */
import { chronological } from "./thread-format";
import type { MemoryOutcome, Message, ShadowMemory } from "./thread-types";

/** The declared Screen 8 reply fallbacks that are not attached to a specific memory. */
export type MemoryThreadNotice = "not_saved" | "limited" | null;

/** One proposed memory projected for the card; the source time is already formatted. */
export interface MemoryProposalItem {
  readonly id: string;
  readonly kindLabel: string;
  readonly content: string;
  /** The source message's time, or null when the source is no longer in the loaded history. */
  readonly sourceLabel: string | null;
}

export interface MemoryOutcomeInput {
  readonly isOwnerShadow: boolean;
  readonly messages: readonly Message[];
}

/**
 * The reply the memory region describes: the newest message when it is a
 * delivered shadow reply. A held or blocked reply never reached the owner, and
 * a newer owner statement means the exchange no longer ends in that reply.
 */
function replyForMemory({ isOwnerShadow, messages }: MemoryOutcomeInput): Message | null {
  if (!isOwnerShadow) return null;
  const ordered = chronological(messages);
  const latest = ordered[ordered.length - 1];
  if (latest === undefined || latest.senderType !== "shadow") return null;
  if (latest.status === "held" || latest.status === "blocked") return null;
  return latest;
}

/** What the latest reply reports it did with the owner statement, or null. */
export function memoryOutcomeFor({
  isOwnerShadow,
  messages,
}: MemoryOutcomeInput): MemoryOutcome | null {
  return replyForMemory({ isOwnerShadow, messages })?.memoryOutcome ?? null;
}

/**
 * Proposed memories sourced from this thread, oldest first so the newest proposal sits closest to
 * the reply that produced it.
 */
export function proposalsForThread(
  memories: readonly ShadowMemory[],
  threadId: string,
): ShadowMemory[] {
  return memories
    .filter(
      (memory) =>
        memory.status === "proposed" &&
        memory.sourceThreadId !== undefined &&
        memory.sourceThreadId !== null &&
        memory.sourceThreadId === threadId,
    )
    .sort(
      (first, second) =>
        Date.parse(first.createdAt) - Date.parse(second.createdAt),
    );
}

export type MemoryNoticeInput = MemoryOutcomeInput;

/**
 * Screen 8 → Not saved and Limited.
 *
 * Only the reply's own outcome chooses a note. A failed memory read or a list
 * with no matching proposal proves nothing about what extraction did.
 */
export function memoryNoticeFor(input: MemoryNoticeInput): MemoryThreadNotice {
  const outcome = memoryOutcomeFor(input);
  if (outcome === "nothing_extracted") return "not_saved";
  if (outcome === "limited") return "limited";
  return null;
}

export interface MemoryRegionInput extends MemoryOutcomeInput {
  readonly memories: readonly ShadowMemory[];
  readonly threadId: string;
}

/** The proposal card and the two notes under the latest reply. */
export interface MemoryRegion {
  readonly proposals: readonly ShadowMemory[];
  readonly notice: MemoryThreadNotice;
}

/**
 * The whole memory region under the latest reply. The card and the notes are
 * exclusive because the same outcome selects all three.
 */
export function memoryRegionFor({
  isOwnerShadow,
  messages,
  memories,
  threadId,
}: MemoryRegionInput): MemoryRegion {
  const outcome = memoryOutcomeFor({ isOwnerShadow, messages });
  return {
    proposals:
      outcome === "proposed" ? proposalsForThread(memories, threadId) : [],
    notice: memoryNoticeFor({ isOwnerShadow, messages }),
  };
}
