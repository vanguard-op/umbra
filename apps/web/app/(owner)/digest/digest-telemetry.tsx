"use client";

/**
 * Screen 27 telemetry (EVT-031, `digest_viewed`).
 *
 * The event fires when the owner actually opens the digest from Home or a notification, not when
 * Home merely renders its card. The dispatcher suppresses product events until the owner accepts
 * the privacy notice, and the ref guard keeps a strict-mode remount from counting twice.
 */
import { useEffect, useRef } from "react";

import { useTelemetry } from "../../../lib/telemetry";

export function DigestTelemetry({
  digestHour,
  enabled,
}: {
  readonly digestHour: number | null;
  readonly enabled: boolean;
}) {
  const telemetry = useTelemetry();
  const sent = useRef(false);

  useEffect(() => {
    if (!enabled || sent.current || digestHour === null) return;
    sent.current = true;
    telemetry.dispatch("digest_viewed", { digestHour });
  }, [digestHour, enabled, telemetry]);

  return null;
}
