"use server";

import { revalidatePath } from "next/cache";

import type { ApiFailure } from "../../../../lib/api/failures";
import { getSessionApi } from "../../../../lib/api/server";

import type { components } from "../../../../lib/api/schema";

import { DEFAULT_TIME_ZONE, isValidTimeZone } from "./time-zones";

export type ProfileFailureCode =
  | "network"
  | "rate_limited"
  | "validation"
  | "photo"
  | "unauthenticated"
  | "server"
  | "unknown";

export type ProfileOutcome =
  | { ok: true; destination: string }
  | {
      ok: false;
      code: ProfileFailureCode;
      /** True when the text profile was saved and only the photo failed (Screen 4 Error). */
      profileSaved?: boolean;
      correlationId?: string;
    };

const MAX_PHOTO_BYTES = 5 * 1024 * 1024;
const ALLOWED_PHOTO_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const LOCALES = new Set(["en-US", "en-GB"]);

function mapFailure(failure: ApiFailure): ProfileOutcome {
  switch (failure.code) {
    case "network":
      return { ok: false, code: "network" };
    case "rate_limited":
      return { ok: false, code: "rate_limited" };
    case "validation":
    case "bad_request":
      return { ok: false, code: "validation" };
    case "unauthenticated":
      return { ok: false, code: "unauthenticated" };
    default:
      return {
        ok: false,
        code: failure.code === "server_error" || failure.code === "unavailable" ? "server" : "unknown",
        ...(failure.correlationId === undefined
          ? {}
          : { correlationId: failure.correlationId }),
      };
  }
}

function photoFrom(formData: FormData): File | null {
  const value = formData.get("photo");
  return value instanceof File && value.size > 0 ? value : null;
}

/**
 * Saves Screen 4 and moves to Shadow Introduction (FEAT-001, EVT-004, NFR-038).
 *
 * The text profile is written first so a failed photo upload never discards the entered name,
 * locale, or time zone; the screen then offers retry or continue-without-photo. A photo is
 * validated against the same type and size constraints the gateway enforces before it leaves the
 * browser boundary. The time zone defaults to `Etc/UTC` and must be an IANA identifier.
 */
export async function saveProfile(formData: FormData): Promise<ProfileOutcome> {
  const session = await getSessionApi();
  if (session === null) return { ok: false, code: "unauthenticated" };

  const rawName = formData.get("displayName");
  const rawLocale = formData.get("locale");
  const rawTimeZone = formData.get("timeZone");
  const displayName = typeof rawName === "string" ? rawName.trim() : "";
  const locale = typeof rawLocale === "string" ? rawLocale : "";
  const timeZone =
    typeof rawTimeZone === "string" && rawTimeZone.trim().length > 0
      ? rawTimeZone.trim()
      : DEFAULT_TIME_ZONE;

  if (displayName.length === 0 || displayName.length > 80 || !LOCALES.has(locale)) {
    return { ok: false, code: "validation" };
  }
  if (locale !== "en-US" && locale !== "en-GB") {
    return { ok: false, code: "validation" };
  }
  if (!isValidTimeZone(timeZone)) return { ok: false, code: "validation" };
  const validatedLocale: components["schemas"]["locale"] = locale;

  const photo = photoFrom(formData);
  if (photo !== null) {
    if (photo.size > MAX_PHOTO_BYTES) return { ok: false, code: "photo" };
    if (photo.type.length > 0 && !ALLOWED_PHOTO_TYPES.has(photo.type)) {
      return { ok: false, code: "photo" };
    }
  }

  const profile = await session.client.call("updateCurrentUser", {
    body: { displayName, locale: validatedLocale, timeZone },
  });
  if (!profile.ok) return mapFailure(profile.failure);

  if (photo !== null) {
    const current = await session.client.call("getCurrentUser");
    const hasPhoto = current.ok && current.data.photoUrl !== undefined;

    const body = new FormData();
    body.set("photo", photo);
    let uploaded = hasPhoto
      ? await session.client.call("replaceCurrentUserPhoto", { body })
      : await session.client.call("uploadCurrentUserPhoto", { body });

    // A concurrent upload can create the photo between the read and the write; the contract
    // reserves 409 for exactly that case, so replace once instead of losing the chosen image.
    if (!uploaded.ok && uploaded.failure.code === "conflict") {
      uploaded = await session.client.call("replaceCurrentUserPhoto", { body });
    }

    if (!uploaded.ok) {
      return {
        ok: false,
        code: "photo",
        profileSaved: true,
        ...(uploaded.failure.correlationId === undefined
          ? {}
          : { correlationId: uploaded.failure.correlationId }),
      };
    }
  }

  revalidatePath("/onboarding/profile");
  return { ok: true, destination: "/onboarding/shadow" };
}
