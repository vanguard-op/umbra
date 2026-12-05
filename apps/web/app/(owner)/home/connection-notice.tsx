"use client";

import { useSyncExternalStore } from "react";

import { Alert } from "../../../components/primitives";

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

export interface ConnectionNoticeProps {
  title: string;
  body: string;
}

/**
 * Offline treatment shared by Home and Conversations (Screens 6 and 7).
 *
 * The server-rendered content stays visible as the last loaded view, and this notice says it may be
 * stale. Neither screen writes, so there is no queued action to disable; the notice never claims a
 * fresh read happened while the browser is offline.
 */
export function ConnectionNotice({ title, body }: ConnectionNoticeProps) {
  const online = useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
  if (online) return null;

  return <Alert tone="warning" title={title}>{body}</Alert>;
}
