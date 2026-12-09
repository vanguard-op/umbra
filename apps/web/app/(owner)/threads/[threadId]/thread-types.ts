/**
 * Types shared by the Screen 8 server composition, its client leaves, and its tests.
 *
 * The entity and envelope types come from the generated C-001 client. `docs/Umbra/schema.md`
 * declares `Message.status` `held` and `blocked` (FEAT-011), but the committed client types were
 * generated before that schema change; `deliveryStatus` narrows the runtime value without casting
 * the contract away.
 */
import type { components, ApiFailureCode } from "../../../../lib/api";
import type { PauseCause } from "../../../../lib/threads/pause";

import type { MemoryProposalItem, MemoryThreadNotice } from "./thread-memory-model";

export type { PauseCause };

/** Message delivery states declared by the schema, including the states the generated types omit. */
export type DeliveryStatus = "sent" | "delivered" | "failed" | "held" | "blocked";

/** What the shadow did with the owner statement a reply answers (C-001 revision 15). */
export type MemoryOutcome = "proposed" | "nothing_extracted" | "limited";

/**
 * `schema.md` and C-001 declare `status` `held` and `blocked` (FEAT-011) and `memoryOutcome`
 * (revision 15), but the committed generated client predates both. Re-state only those properties so
 * the screen reads the reply's outcome without casting the contract away. `memoryOutcome` stays
 * optional because a reply recorded before the property existed carries null or omits it.
 */
export type Message = Omit<components["schemas"]["Message"], "status"> & {
  status: DeliveryStatus;
  memoryOutcome?: MemoryOutcome | null;
};

/**
 * The schema and C-001 revision 14 project pauseCauses, pausedByUserId, and pausedAt, but the
 * committed generated client predates that revision. Re-state only those three properties so the
 * screen reads the pause state without casting the contract away. pauseCauses stays optional
 * because a payload recorded before the property existed reads as a safety pause.
 */
export type Thread = components["schemas"]["Thread"] & {
  pauseCauses?: readonly PauseCause[];
  pausedByUserId?: string | null;
  pausedAt?: string | null;
};

export type ThreadDetail = Omit<components["schemas"]["ThreadDetail"], "thread"> & {
  thread: Thread;
};
export type ThreadParticipant = components["schemas"]["ThreadParticipant"];
export type UserSummary = components["schemas"]["UserSummary"];
export type Shadow = components["schemas"]["Shadow"];
export type Action = components["schemas"]["Action"];
export type Approval = components["schemas"]["Approval"];
export type ApprovalListItem = components["schemas"]["ApprovalListItem"];
export type Friendship = components["schemas"]["Friendship"];
export type Report = components["schemas"]["Report"];
export type ReportStatus = Report["status"];
export type Block = components["schemas"]["Block"];
export type ShadowMemory = components["schemas"]["ShadowMemory"];
export type MemoryKind = ShadowMemory["kind"];
/**
 * `schema.md` and C-001 declare `Report.category` `safety` for a case the safety check opens
 * (FEAT-011), but the committed generated client predates that revision. Re-state the union so a
 * system-filed report is typed without casting the contract away.
 */
export type ReportCategory = components["schemas"]["Report"]["category"] | "safety";

/** The classes a person may choose when filing; `safety` is a system-opened case only. */
export type UserReportCategory = Exclude<ReportCategory, "safety">;
export type FriendshipConsent = Friendship["shadowConsent"];
export type ThreadStatus = Thread["status"];

/** Risk classes a hold can carry (schema.md → MessageHold.category). */
export type HoldCategory = "self_harm" | "violence" | "sexual" | "coercion" | "unclassified";

/** Review states a hold can carry (schema.md → MessageHold.status). */
export type HoldStatus = "held" | "cleared" | "blocked";

/**
 * The owner-visible slice of a hold, projected by C-001 revision 8. Reviewer identity is never
 * part of this slice, and severity is the only classifier score exposed to a sender.
 */
export interface HeldMessage {
  messageId: string;
  category: HoldCategory;
  /** Classifier score from 0 to 1; absent or null when the safety check did not run. */
  severity?: number | null;
  reason: string;
  status: HoldStatus;
}

/** The two Action parameters an approved decision may change (C-001 revision 5, FEAT-007). */
export interface ApprovalActionEdits {
  description?: string;
  costCents?: number;
}

/**
 * The decision response. `previousAction` is present only when the owner edited the action before
 * approving, so the screen can show both versions at decision time (C-001 revision 5).
 */
export interface ApprovalDecision {
  approval: Approval;
  action: Action;
  previousAction?: Action;
}

/** A failure safe to hand to a client: no provider text or Problem.detail leaves the server. */
export interface SafeFailure {
  code: ApiFailureCode;
  status: number;
  correlationId?: string;
}

export type ActionResult<T> =
  | { ok: true; data: T }
  | { ok: false; failure: SafeFailure };

/** The friendship behind a shadow-to-shadow thread, as Screen 8 reads it. */
export interface ThreadFriendship {
  id: string;
  /** A revoked friendship leaves the thread readable and read-only (Screen 8 → Ended). */
  status: Friendship["status"];
  shadowConsent: FriendshipConsent;
}

export interface ThreadScreenProps {
  thread: ThreadDetail;
  messages: Message[];
  approval: ApprovalListItem | null;
  friendship: ThreadFriendship | null;
  currentUserId: string;
  locale: string;
  /** IANA zone from the C-001 User projection; timestamps format in it on both sides. */
  timeZone: string;
  /** ISO instant captured by the server so the first client render matches hydration. */
  initialNow: string;
  /** Holds projected alongside the thread history by C-001 revision 8. */
  heldMessages?: readonly HeldMessage[];
  /** The viewer's latest report on this thread, if one was filed (FEAT-010, Screen 8). */
  report?: Report | null;
  /** The read of the viewer's reports failed; the notice offers its own retry. */
  reportsError?: boolean;
  /** The viewer's block of the other person, if one exists (FEAT-010, Screen 8). */
  block?: Block | null;
  /** The other person blocked the viewer: the thread is read-only with no block label. */
  contactUnavailable?: boolean;
  /** Proposed memories sourced from this thread, rendered after the reply (Screen 8). */
  proposals?: readonly MemoryProposalItem[];
  /** The declared "not saved" and "limited" fallbacks for an owner-shadow reply. */
  memoryNotice?: MemoryThreadNotice;
}

/** Narrows a select value to the report classes a person may file. */
export function isReportCategory(value: string): value is UserReportCategory {
  return (
    value === "harassment" ||
    value === "impersonation" ||
    value === "sexual" ||
    value === "self_harm" ||
    value === "spam" ||
    value === "privacy"
  );
}

/** Reads a message's delivery state. */
export function deliveryStatus(message: Message): DeliveryStatus {
  return message.status;
}

/** Whether the current user sent the message, directly or through their own shadow. */
export function isOwnMessage(
  message: Message,
  currentUserId: string,
  shadows: readonly Shadow[],
): boolean {
  if (message.senderUserId === currentUserId) return true;
  if (message.senderShadowId === undefined) return false;
  return shadows.some(
    (shadow) => shadow.id === message.senderShadowId && shadow.userId === currentUserId,
  );
}
