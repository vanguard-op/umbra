"use client";

import { useSyncExternalStore } from "react";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

const onlineSnapshot = (): boolean => navigator.onLine;
/** The server cannot know the connection state; it renders the online view and the client corrects. */
const serverSnapshot = (): boolean => true;

/**
 * Browser connection state for the Settings screens.
 *
 * Screens 12, 17, and 18 keep their last loaded content visible while offline and disable writes;
 * this hook is the one place that reads `navigator.onLine` so every screen treats the state alike.
 */
export function useOnline(): boolean {
  return useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
}
