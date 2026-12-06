"use client";

/**
 * Crisis resources shown beside a self-harm hold (Screen 8 → Crisis resources; FEAT-011).
 *
 * EVT-025 fires when the resources are displayed. The published hotline text is always present, so
 * a link that fails still leaves the reader with the emergency number.
 */
import { useEffect, useRef } from "react";

import { Alert, buttonClassName } from "../../../../components/primitives";
import { useTelemetry } from "../../../../lib/telemetry";

import { threadCopy } from "./thread-copy";

export function CrisisResources() {
  const telemetry = useTelemetry();
  const sent = useRef(false);

  useEffect(() => {
    if (sent.current) return;
    sent.current = true;
    telemetry.dispatch("crisis_resource_shown", { category: "self_harm" });
  }, [telemetry]);

  return (
    <Alert tone="error" title={threadCopy.crisis.title}>
      <div className="flex flex-col gap-3">
        <p>{threadCopy.crisis.body}</p>
        <p>{threadCopy.crisis.hotline}</p>
        <p className="text-caption">{threadCopy.crisis.fallback}</p>
        <div>
          <a
            href="https://988lifeline.org"
            target="_blank"
            rel="noreferrer"
            className={buttonClassName("outline")}
          >
            {threadCopy.crisis.link}
          </a>
        </div>
      </div>
    </Alert>
  );
}
