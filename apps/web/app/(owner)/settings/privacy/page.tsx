import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "@/lib/api/server";

import { privacyDataCopy } from "../copy";
import {
  deleteAccountAction,
  endDeletedSessionAction,
  resumeSignInAction,
} from "./privacy-actions";
import { PrivacyView } from "./privacy-view";

export const metadata: Metadata = {
  title: "Privacy and data",
  description: privacyDataCopy.intro,
};

/**
 * Screen 24: the deletion window, the data-copy request, and account deletion (FEAT-015, Flow 8).
 *
 * The account read decides only whether deletion is available: a failed read keeps the window and
 * the copy request usable while the delete action stays disabled, and an account already marked
 * deleted shows the pending notice and ends the surviving session.
 */
export default async function PrivacyPage() {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome");

  const result = await session.client.call("getCurrentUser");

  // The layout gate trusts the cookie, so a session the gateway has already ended still reaches
  // this page. It renders the screen's own sign-in state instead of redirecting, which keeps the
  // owner's place and the return path to this screen (Screen 24 → Session expired).
  const sessionEnded = !result.ok && result.failure.code === "unauthenticated";

  return (
    <PrivacyView
      loadFailed={!result.ok && !sessionEnded}
      sessionEnded={sessionEnded}
      pendingDeletion={result.ok && result.data.status === "deleted"}
      onDelete={deleteAccountAction}
      onEndSession={endDeletedSessionAction}
      onSignIn={resumeSignInAction}
    />
  );
}
