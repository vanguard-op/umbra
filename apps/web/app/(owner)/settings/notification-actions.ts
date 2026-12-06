"use server";

import { revalidatePath } from "next/cache";

import type { components } from "../../../lib/api/schema";

import { isValidClock } from "./format";
import { actionFailure, ownerClient } from "./session";
import type { ActionResult } from "./types";

export type NotificationChannel =
  components["schemas"]["NotificationPreference"]["channels"];

export interface NotificationInput {
  digestHour: number;
  channels: NotificationChannel;
  /** Both null clears the window; both set together is the only other legal pair (Screen 18). */
  quietStart: string | null;
  quietEnd: string | null;
}

const CHANNELS: readonly NotificationChannel[] = ["push", "email", "both", "none"];

function validQuiet(start: string | null, end: string | null): boolean {
  if (start === null && end === null) return true;
  if (start === null || end === null) return false;
  return isValidClock(start) && isValidClock(end);
}

/**
 * Creates or replaces the owner's digest and quiet-hours preference (C-001
 * `putNotificationPreference`, Screen 18, FEAT-012).
 *
 * The client validates the same pair for its disabled Save; this check is the server's own defence
 * before the write. Omitting the quiet fields replaces a saved window with none, which is the
 * contract's documented upsert behaviour. The home digest card reads the same preference, so its
 * path is revalidated too.
 */
export async function saveNotificationAction(
  input: NotificationInput,
): Promise<ActionResult> {
  if (
    !Number.isInteger(input.digestHour) ||
    input.digestHour < 0 ||
    input.digestHour > 23
  ) {
    return { ok: false, code: "invalid" };
  }
  if (!CHANNELS.includes(input.channels)) return { ok: false, code: "invalid" };
  if (!validQuiet(input.quietStart, input.quietEnd)) {
    return { ok: false, code: "invalid" };
  }

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const body: components["schemas"]["PutNotificationPreferenceRequest"] = {
    digestHour: input.digestHour,
    channels: input.channels,
    ...(input.quietStart === null || input.quietEnd === null
      ? {}
      : { quietStart: input.quietStart, quietEnd: input.quietEnd }),
  };
  const result = await owner.client.call("putNotificationPreference", { body });
  if (!result.ok) return actionFailure(result.failure);

  revalidatePath("/settings");
  revalidatePath("/home");
  return { ok: true };
}
