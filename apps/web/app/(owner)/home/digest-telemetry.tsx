"use client";

/**
 * Screen 6 digest telemetry (EVT-031).
 *
 * The digest is one section of Home, so the event fires when that section actually becomes visible
 * rather than on every Home load. The dispatcher drops the event until the owner accepts the
 * privacy notice, and the ref guard keeps a strict-mode remount from counting twice.
 */
import { useEffect, useRef } from "react";

import { useTelemetry } from "../../../lib/telemetry";

export interface DigestTelemetryProps {
  readonly digestHour: number;
  readonly enabled: boolean;
}

export function DigestTelemetry({ digestHour, enabled }: DigestTelemetryProps) {
  const telemetry = useTelemetry();
  const targetRef = useRef<HTMLDivElement>(null);
  const sent = useRef(false);

  useEffect(() => {
    if (!enabled || sent.current) return;

    const send = (): void => {
      if (sent.current) return;
      sent.current = true;
      telemetry.dispatch("digest_viewed", { digestHour });
    };

    const node = targetRef.current;
    if (node === null || typeof IntersectionObserver === "undefined") {
      send();
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) send();
      },
      { threshold: 0.2 },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [digestHour, enabled, telemetry]);

  return <div ref={targetRef} aria-hidden="true" className="h-1 w-full" />;
}
