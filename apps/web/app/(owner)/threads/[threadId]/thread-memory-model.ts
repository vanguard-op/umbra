/**
 * Screen 8's memory-proposal projection (FEAT-002, Flow 7).
 *
 * A proposal is a proposed ShadowMemory whose source is this conversation; the card renders after
 * the reply that followed the owner's statement. C-001 projects neither the extraction outcome nor
 * a "limited" flag on Message, so the screen reads the two declared fallbacks from what it can
 * observe: a successful memory read that produced no proposal for the latest statement means the
 * statement was not saved, and an unavailable memory read means the reply ran on the profile only.
 */
import { chronological } from "./thread-format";
import type { Message, ShadowMemory } from "./thread-types";

/** The declared Screen 8 fallbacks that are not attached to a specific message. */
export type MemoryThreadNotice = "not_saved" | "limited" | null;

/** One proposed memory projected for the card; the source time is already formatted. */
export interface MemoryProposalItem {
  readonly id: string;
  readonly kindLabel: string;
  readonly content: string;
  /** The source message's time, or null when the source is no longer in the loaded history. */
  readonly sourceLabel: string | null;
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

export interface MemoryNoticeInput {
  readonly isOwnerShadow: boolean;
  readonly messages: readonly Message[];
  /**
   * Every memory the latest read returned. A proposal, a confirmed memory, and one the owner
   * dismissed all show that extraction kept something from the statement; only the absence of any
   * memory means nothing was saved.
   */
  readonly memories: readonly ShadowMemory[];
  /** The memory read failed for a reason that means the store is unavailable. */
  readonly memoryUnavailable: boolean;
}

/**
 * Screen 8 → Not saved and Limited.
 *
 * Limited wins when the memory read itself reports the store unavailable: the reply cannot have
 * read what the shadow knows. Otherwise a statement whose reply arrived with no proposal for it is
 * the "not saved" state Flow 7 alternate path A declares; a cleared hold or a system notice is not
 * a reply, so neither triggers it.
 */
export function memoryNoticeFor({
  isOwnerShadow,
  messages,
  memories,
  memoryUnavailable,
}: MemoryNoticeInput): MemoryThreadNotice {
  if (!isOwnerShadow) return null;

  const ordered = chronological(messages);
  const latest = ordered[ordered.length - 1];
  const replied =
    latest !== undefined &&
    latest.senderType === "shadow" &&
    latest.status !== "held" &&
    latest.status !== "blocked";

  if (memoryUnavailable) {
    return replied ? "limited" : null;
  }
  if (!replied || latest === undefined) return null;

  const statement = [...ordered]
    .reverse()
    .find((message) => message.senderType === "human");
  if (statement === undefined) return null;
  if (Date.parse(statement.createdAt) > Date.parse(latest.createdAt)) return null;

  const remembered = memories.some(
    (memory) => memory.sourceMessageId === statement.id,
  );
  return remembered ? null : "not_saved";
}
