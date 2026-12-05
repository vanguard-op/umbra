"use client";

import { useEffect, useState } from "react";

import { Alert } from "../../../components/primitives";

export interface ConnectionNoticeProps {
  title: string;
  body: string;
}

/**
 * Offline notice for a static entry screen (Screen 1 Offline). It reads the browser's connection
 * state after mount, so the server-rendered markup never claims a state it cannot know, and it
 * follows later online/offline events instead of sampling once.
 */
export function ConnectionNotice({ title, body }: ConnectionNoticeProps) {
  const [online, setOnline] = useState(true);

  useEffect(() => {
    const update = () => setOnline(navigator.onLine);
    update();
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);

  if (online) return null;

  return (
    <div className="mx-auto w-full max-w-5xl px-4 pb-6 tablet:px-6">
      <Alert tone="warning" title={title}>
        {body}
      </Alert>
    </div>
  );
}
