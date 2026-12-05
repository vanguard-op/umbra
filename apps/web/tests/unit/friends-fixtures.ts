/**
 * Fixtures for the friend-area screens (Screens 9–11, Flow 2).
 *
 * They mirror the C-001 projections exactly: a friendship always carries its counterpart and the
 * scope the addressee granted, and an invitation never carries `tokenHash` or the plaintext token.
 */
import type { components } from "../../lib/api/schema";

export type FriendshipListItem = components["schemas"]["FriendshipListItem"];
export type InviteView = components["schemas"]["InviteView"];
export type ShadowConsent = components["schemas"]["shadowConsent"];

export interface FriendshipOptions {
  requesterId?: string;
  addresseeId?: string;
  status?: components["schemas"]["Friendship_properties-status"];
  shadowConsent?: ShadowConsent;
  name?: string;
  counterpartId?: string;
}

export function friendshipItem(
  id: string,
  options: FriendshipOptions = {},
): FriendshipListItem {
  return {
    friendship: {
      id,
      requesterId: options.requesterId ?? "me",
      addresseeId: options.addresseeId ?? "them",
      status: options.status ?? "accepted",
      shadowConsent: options.shadowConsent ?? "one_time",
      createdAt: "2026-11-20T10:00:00.000Z",
    },
    counterpart: {
      id: options.counterpartId ?? "them",
      displayName: options.name ?? "Mira Chen",
    },
  };
}

export interface InviteOptions {
  invitedEmail?: string;
  status?: InviteView["status"];
  expiresAt?: string;
}

export function inviteItem(id: string, options: InviteOptions = {}): InviteView {
  return {
    id,
    ownerId: "me",
    status: options.status ?? "pending",
    createdAt: "2026-12-01T10:00:00.000Z",
    expiresAt: options.expiresAt ?? "2026-12-08T10:00:00.000Z",
    ...(options.invitedEmail === undefined ? {} : { invitedEmail: options.invitedEmail }),
  };
}
