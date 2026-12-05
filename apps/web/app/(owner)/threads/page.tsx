import type { Metadata } from "next";
import { Suspense } from "react";

import { ConversationsScreen, type SearchParams } from "../home/conversations-screen";
import { ConversationsSkeleton } from "../home/conversations-view";

export const metadata: Metadata = {
  title: "Conversations — Umbra",
};

/** Screen 7: the thread list with search, filters, and every declared state (FEAT-004). */
export default function ThreadsPage({ searchParams }: { searchParams: SearchParams }) {
  return (
    <Suspense fallback={<ConversationsSkeleton />}>
      <ConversationsScreen searchParams={searchParams} />
    </Suspense>
  );
}
