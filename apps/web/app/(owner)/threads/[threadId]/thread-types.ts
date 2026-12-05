/**
 * Types shared by the Screen 8 server composition, its client leaves, and its tests.
 *
 * The entity and envelope types come from the generated C-001 client. `docs/Umbra/schema.md`
 * declares `Message.status` `held` and `blocked` (FEAT-011), but the committed client types were
 * generated before that schema change; `deliveryStatus` narrows the runtime value without casting
 * the contract away.
 */
import type { components, ApiFailureCode } from "../../../../lib/api";

/** Message delivery states declared by the schema, including the states the generated types omit. */
export type DeliveryStatus = "sent" | "delivered" | "failed" | "held" | "blocked";

/**
 * `schema.md` and C-001 declare `held` and `blocked` (FEAT-011), but the committed generated client
 * predates that revision. Re-state only the status union from the schema so held messages are typed
 * without casting the contract away.
 */
export type Message = Omit<components["schemas"]["Message"], "status"> & {
  status: DeliveryStatus;
};
export type Thread = components["schemas"]["Thread"];
export type ThreadDetail = components["schemas"]["ThreadDetail"];
export type ThreadParticipant = components["schemas"]["ThreadParticipant"];
export type UserSummary = components["schemas"]["UserSummary"];
export type Shadow = components["schemas"]["Shadow"];
export type Action = components["schemas"]["Action"];
export type Approval = components["schemas"]["Approval"];
export type ApprovalListItem = components["schemas"]["ApprovalListItem"];
export type Friendship = components["schemas"]["Friendship"];
export type Report = components["schemas"]["Report"];
export type ReportCategory = components["schemas"]["Report"]["category"];
export type FriendshipConsent = Friendship["shadowConsent"];
export type ThreadStatus = Thread["status"];

/** Risk classes a hold can carry (schema.md → MessageHold.category). */
export type HoldCategory = "self_harm" | "violence" | "sexual" | "coercion" | "unclassified";

/**
 * The owner-visible slice of a hold. C-001 revision 3 does not project MessageHold yet, so the
 * server composition supplies an empty set; the screen still renders the held/blocked state from
 * `Message.status` and accepts this projection when the contract exposes it.
 */
export interface HeldMessage {
  messageId: string;
  category: HoldCategory;
  reason: string;
  status: "held" | "cleared" | "blocked";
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

export interface ThreadScreenProps {
  thread: ThreadDetail;
  messages: Message[];
  approval: ApprovalListItem | null;
  friendship: { id: string; shadowConsent: FriendshipConsent } | null;
  currentUserId: string;
  locale: string;
  /** IANA zone from the C-001 User projection; timestamps format in it on both sides. */
  timeZone: string;
  /** ISO instant captured by the server so the first client render matches hydration. */
  initialNow: string;
  /** Holds projected for this thread; empty until C-001 exposes MessageHold. */
  heldMessages?: readonly HeldMessage[];
}

/** Narrows a select value to the report classes C-001 accepts. */
export function isReportCategory(value: string): value is ReportCategory {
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
