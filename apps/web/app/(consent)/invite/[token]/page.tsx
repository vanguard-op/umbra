import type { Metadata } from "next";
import { Suspense } from "react";

import { InviteConsentLoading } from "./invite-consent-view";
import { InviteConsentScreen } from "./invite-consent-screen";

export const metadata: Metadata = {
  title: "Invitation",
};

interface InvitePageProps {
  readonly params: Promise<{ readonly token: string }>;
}

/**
 * The public invite route (Flow 2; C-001 invitation context).
 *
 * The invitation read is streamed behind the consent skeleton so the recipient sees the shape of
 * the decision while the gateway answers. The route never renders the owner shell, never requires
 * an install, and completes for a signed-out visitor by returning them here after sign-in or
 * account creation.
 */
export default async function InvitePage({ params }: InvitePageProps) {
  const { token } = await params;

  return (
    <Suspense fallback={<InviteConsentLoading />}>
      <InviteConsentScreen token={token} />
    </Suspense>
  );
}
