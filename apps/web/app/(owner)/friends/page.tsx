import type { Metadata } from "next";
import { Suspense } from "react";

import { FriendsScreen } from "./friends-screen";
import { FriendsSkeleton } from "./friends-view";

export const metadata: Metadata = {
  title: "Friends — Umbra",
};

/** Screen 9: accepted friends, their consent scope, and the groups policy can use (FEAT-003). */
export default function FriendsPage() {
  return (
    <Suspense fallback={<FriendsSkeleton />}>
      <FriendsScreen />
    </Suspense>
  );
}
