/**
 * Pause-cause rules shared by Screens 7 and 8 (FEAT-004, C-001 revision 14).
 *
 * A thread carries every cause holding it, and delivery resumes only when the list is empty. An
 * owner pause is resumable only by the owner who set it and only while no other cause holds; a
 * safety or provider pause has no client control (Screen 8 → States).
 */
export type PauseCause = "owner" | "safety" | "provider";

export interface PausableThread {
  status: "active" | "paused" | "closed";
  pauseCauses?: readonly PauseCause[];
  pausedByUserId?: string | null;
}

/**
 * The causes holding a thread. A thread recorded as paused before the property existed reads as
 * carrying the safety cause, and an active or closed thread carries none.
 */
export function pauseCausesFor(thread: PausableThread): PauseCause[] {
  const causes = thread.pauseCauses;
  if (Array.isArray(causes) && causes.length > 0) {
    return [...new Set(causes)];
  }
  return thread.status === "paused" ? ["safety"] : [];
}

/**
 * Whether the viewer may resume the thread: they set the owner pause and no safety or provider
 * cause also holds it, because the pausing owner never clears another cause (Screen 8; FEAT-004).
 */
export function canResumeThread(thread: PausableThread, viewerId: string): boolean {
  if (thread.status !== "paused") return false;
  const causes = pauseCausesFor(thread);
  return (
    causes.length === 1 &&
    causes[0] === "owner" &&
    thread.pausedByUserId === viewerId
  );
}

/** Whether a new owner pause may be set; only an active thread accepts one (Screen 8 → Pause). */
export function canPauseThread(thread: PausableThread): boolean {
  return thread.status === "active" && pauseCausesFor(thread).length === 0;
}
