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
 * Browser connection state for the friend screens (Screens 9–11).
 *
 * The server-rendered content stays visible as the last loaded view. A write disabled by this value
 * always shows its reason in the screen's offline notice, so a control never goes quiet unexplained.
 */
export function useOnline(): boolean {
  return useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
}
