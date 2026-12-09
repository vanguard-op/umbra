/**
 * Result shapes returned from the friend-area server actions to their client callers.
 *
 * A failure carries a screen-mappable code, never the provider's Problem body: the contract's
 * `Problem.detail` is untrusted display text and must not cross the server action boundary.
 */
import type { components } from "../../../lib/api/schema";

export type ActionFailureCode =
  | "session"
  | "offline"
  | "forbidden"
  | "conflict"
  | "expired"
  | "invalid"
  | "unavailable"
  | "error";

export type DecideFriendshipResult = { ok: true } | { ok: false; code: ActionFailureCode };

export type CreateInviteResult =
  | { ok: true; invite: components["schemas"]["InviteView"]; token: string }
  | { ok: false; code: ActionFailureCode };

export type ResolveInviteResult = { ok: true } | { ok: false; code: ActionFailureCode };

export type BlockFriendResult =
  | { ok: true; block: components["schemas"]["Block"] }
  | { ok: false; code: ActionFailureCode };

export type UnblockFriendResult = { ok: true } | { ok: false; code: ActionFailureCode };

export type UpdateConsentResult =
  | { ok: true; friendship: components["schemas"]["Friendship"] }
  | { ok: false; code: ActionFailureCode };

export type RemoveFriendResult = { ok: true } | { ok: false; code: ActionFailureCode };
