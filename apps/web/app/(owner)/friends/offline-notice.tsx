"use client";

import { Alert } from "../../../components/primitives";

import { useOnline } from "./use-online";

export interface OfflineNoticeProps {
  title: string;
  body: string;
}

/**
 * Offline treatment shared by Screens 9–11 (branding.md → Motion, Screen states → Offline).
 *
 * The last server-rendered list or request stays visible and this notice says it may be stale. The
 * screen that owns a write disables it separately and cites the same reason.
 */
export function OfflineNotice({ title, body }: OfflineNoticeProps) {
  const online = useOnline();
  if (online) return null;

  return (
    <Alert tone="warning" title={title}>
      {body}
    </Alert>
  );
}
