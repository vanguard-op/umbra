"use server";

import { revalidatePath } from "next/cache";

import type { ApiFailure } from "../../../../lib/api/failures";
import { getSessionApi } from "../../../../lib/api/server";

export type ShadowTone = "plain" | "warm" | "formal";

export type ShadowFailureCode =
  | "network"
  | "rate_limited"
  | "validation"
  | "unauthenticated"
  | "server"
  | "unknown";

export type ShadowOutcome =
  | { ok: true; destination: string }
  | { ok: false; code: ShadowFailureCode; correlationId?: string };

export type PreviewOutcome =
  | { ok: true; text: string; generated: boolean }
  | { ok: false; code: "unavailable" | ShadowFailureCode };

function mapFailure(failure: ApiFailure): ShadowFailureCode {
  switch (failure.code) {
    case "network":
      return "network";
    case "rate_limited":
      return "rate_limited";
    case "validation":
    case "bad_request":
      return "validation";
    case "unauthenticated":
      return "unauthenticated";
    default:
      return failure.code === "server_error" || failure.code === "unavailable"
        ? "server"
        : "unknown";
  }
}

function isTone(value: string): value is ShadowTone {
  return value === "plain" || value === "warm" || value === "formal";
}

/**
 * Saves the shadow's name and creation-time tone (Screen 5, FEAT-002/013 slice).
 *
 * Tone overrides per relationship arrive with FEAT-013; this screen owns only the creation-time
 * preset. The action revalidates the route so a later render reads the saved shadow.
 */
export async function saveShadow(input: { name: string; tone: string }): Promise<ShadowOutcome> {
  const session = await getSessionApi();
  if (session === null) return { ok: false, code: "unauthenticated" };

  const name = input.name.trim();
  if (name.length === 0 || name.length > 40 || !isTone(input.tone)) {
    return { ok: false, code: "validation" };
  }

  const result = await session.client.call("updateCurrentShadow", {
    body: { name, tone: input.tone },
  });
  if (!result.ok) return { ok: false, code: mapFailure(result.failure) };

  revalidatePath("/onboarding/shadow");
  return { ok: true, destination: "/home" };
}

/**
 * Requests a sample reply in the chosen tone (FEAT-013 preview).
 *
 * A model outage is not an error on this screen: the caller keeps the entered values and shows the
 * declared written sample with "not generated". Every other failure is mapped so the caller can do
 * the same without surfacing provider text.
 */
export async function previewShadow(tone: string): Promise<PreviewOutcome> {
  if (!isTone(tone)) return { ok: false, code: "validation" };

  const session = await getSessionApi();
  if (session === null) return { ok: false, code: "unauthenticated" };

  const result = await session.client.call("previewShadowReply", { body: { tone } });
  if (!result.ok) {
    if (result.failure.code === "unavailable" || result.failure.code === "server_error") {
      return { ok: false, code: "unavailable" };
    }
    return { ok: false, code: mapFailure(result.failure) };
  }

  return {
    ok: true,
    text: result.data.text,
    generated: result.data.generated,
  };
}
