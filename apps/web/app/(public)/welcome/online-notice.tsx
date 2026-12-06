"use client";

import { useSyncExternalStore } from "react";

import { Alert } from "@/components/primitives";
import { getOnboardingCopy } from "../onboarding-copy";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

const onlineSnapshot = (): boolean => navigator.onLine;
/** The server cannot know the connection; it renders online and the client corrects on hydration. */
const serverSnapshot = (): boolean => true;

/**
 * Screen 1's Offline state. The page stays exactly as written; only the notice appears, so a
 * visitor never loses the promise or the two entry actions while the connection is down.
 */
export function WelcomeOnlineNotice() {
  const online = useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
  if (online) return null;

  const copy = getOnboardingCopy();
  return (
    <Alert tone="info" title={copy.welcome.offlineTitle}>
      {copy.welcome.offlineBody}
    </Alert>
  );
}
