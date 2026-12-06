"use client";

/**
 * Shared client notices for the owner screens (Screens 6–11).
 *
 * The connection state is a browser API, so only this leaf reads it. A write that the screen
 * disables for being offline names the reason through the same notice, never a silent control.
 */
import { useTransition } from "react";
import { useRouter } from "next/navigation";
import { useSyncExternalStore } from "react";

import { Alert, Button } from "../../../components/primitives";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

const onlineSnapshot = (): boolean => navigator.onLine;
/** The server cannot know the connection state; it renders online and the client corrects. */
const serverSnapshot = (): boolean => true;

export function useOnline(): boolean {
  return useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
}

export interface OfflineNoticeProps {
  readonly title: string;
  readonly body: string;
}

/** The screen's cached content stays visible beneath this notice; only writes wait. */
export function OfflineNotice({ title, body }: OfflineNoticeProps) {
  const online = useOnline();
  if (online) return null;
  return (
    <Alert tone="warning" title={title}>
      {body}
    </Alert>
  );
}

export interface RetryButtonProps {
  readonly label: string;
}

/**
 * Re-runs the server composition for the current route. The failed region alone is retried; the
 * rest of the screen keeps its loaded content.
 */
export function RetryButton({ label }: RetryButtonProps) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();

  return (
    <Button
      variant="outline"
      isPending={pending}
      onClick={() => {
        startTransition(() => {
          router.refresh();
        });
      }}
    >
      {label}
    </Button>
  );
}
