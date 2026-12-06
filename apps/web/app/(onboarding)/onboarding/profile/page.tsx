import type { Metadata } from "next";

import { getSessionApi } from "@/lib/api/server";
import { sanitizeReturnPath } from "@/lib/auth/return-path";

import { ProfileForm, type ProfileInitialValues } from "./profile-form";
import { DEFAULT_TIME_ZONE, timeZoneOptions } from "./time-zones";

export const metadata: Metadata = {
  title: "Profile",
};

interface ProfilePageProps {
  readonly searchParams: Promise<{
    readonly next?: string | string[];
  }>;
}

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 4: Profile Setup (FEAT-001, NFR-038, Flow 1).
 *
 * The page reads the owner's stored profile so a returning owner edits real values and a new owner
 * starts from the contract defaults. The layout has already established the session; a gateway
 * failure becomes the screen's load-error state rather than a redirect that would drop the flow.
 */
export default async function ProfilePage({ searchParams }: ProfilePageProps) {
  const params = await searchParams;
  const next = sanitizeReturnPath(first(params.next));

  const api = await getSessionApi();
  let initial: ProfileInitialValues | null = null;
  let loadError = true;

  if (api !== null) {
    const current = await api.client.call("getCurrentUser");
    if (current.ok) {
      initial = {
        displayName: current.data.displayName,
        locale: current.data.locale,
        timeZone: current.data.timeZone,
      };
      loadError = false;
    }
  }

  return (
    <ProfileForm
      initial={initial}
      timeZones={timeZoneOptions(initial?.timeZone ?? DEFAULT_TIME_ZONE)}
      loadError={loadError}
      {...(next === null ? {} : { next })}
    />
  );
}
