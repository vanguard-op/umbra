import type { Metadata } from "next";
import { Suspense } from "react";

import { InviteConsentScreen } from "./invite-consent-screen";
import { InviteConsentSkeleton } from "./invite-consent-view";

export const metadata: Metadata = {
  title: "Invitation — Umbra",
};

/**
 * The route a shared invite link opens (Flow 2). It renders outside the owner shell so a signed-out
 * recipient with no account can complete account creation or sign-in and come back to consent.
 */
export default function InviteConsentPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  return (
    <Suspense fallback={<InviteConsentSkeleton />}>
      <InviteConsentScreen params={params} />
    </Suspense>
  );
}
