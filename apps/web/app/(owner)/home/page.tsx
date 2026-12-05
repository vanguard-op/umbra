import type { Metadata } from "next";
import { Suspense } from "react";

import { HomeScreen } from "./home-screen";
import { HomeSkeleton } from "./home-view";

export const metadata: Metadata = {
  title: "Home — Umbra",
};

/** Screen 6: the decision card, active threads, and the invitation action (FEAT-004, FEAT-007). */
export default function HomePage() {
  return (
    <Suspense fallback={<HomeSkeleton />}>
      <HomeScreen />
    </Suspense>
  );
}
