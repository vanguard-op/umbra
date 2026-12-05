import type { Metadata } from "next";
import { Suspense } from "react";

import { RequestsScreen, type RequestsSearchParams } from "./requests-screen";
import { RequestsSkeleton } from "./requests-view";

export const metadata: Metadata = {
  title: "Friend requests — Umbra",
};

/** Screen 10: the consent choice for a pending request (FEAT-003, FEAT-009). */
export default function FriendRequestsPage({
  searchParams,
}: {
  searchParams: RequestsSearchParams;
}) {
  return (
    <Suspense fallback={<RequestsSkeleton />}>
      <RequestsScreen searchParams={searchParams} />
    </Suspense>
  );
}
