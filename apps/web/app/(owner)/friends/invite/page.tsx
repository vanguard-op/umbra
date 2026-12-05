import type { Metadata } from "next";
import { Suspense } from "react";

import { InviteScreen } from "./invite-screen";
import { InviteSkeleton } from "./invite-view";

export const metadata: Metadata = {
  title: "Invite a friend — Umbra",
};

/** Screen 11: create a single-use link, copy or share it, or send it by email (FEAT-003). */
export default function InviteFriendPage() {
  return (
    <Suspense fallback={<InviteSkeleton />}>
      <InviteScreen />
    </Suspense>
  );
}
