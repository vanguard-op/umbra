"use client";

/**
 * Screen 8 view telemetry: the thread becoming readable (EVT-009) and the agent disclosure being
 * shown (EVT-028). Both fire once per mounted thread; the dispatcher drops them until the owner
 * accepts the privacy notice.
 */
import { useEffect, useRef } from "react";

import { useTelemetry } from "../../../../lib/telemetry";

import type { Thread } from "./thread-types";

export interface ThreadTelemetryProps {
  readonly kind: Thread["kind"];
}

export function ThreadTelemetry({ kind }: ThreadTelemetryProps) {
  const telemetry = useTelemetry();
  const sent = useRef(false);

  useEffect(() => {
    if (sent.current) return;
    sent.current = true;
    telemetry.dispatch("thread_opened", { kind });
    telemetry.dispatch("disclosure_rendered", { kind });
  }, [kind, telemetry]);

  return null;
}
