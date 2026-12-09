/**
 * Analytics transport for the owner web client (EVT-001–EVT-044; analytics.md → Error &
 * Performance Monitoring).
 *
 * Core validates and gates every event; this module only moves an accepted event to the collector.
 * The collector address is `NEXT_PUBLIC_UMBRA_ANALYTICS_URL`, which carries no secret. A deployment
 * that has not configured a collector drops events rather than retrying against a guessed endpoint.
 */
import type { TelemetryEvent, TelemetryTransport } from "@umbra/core";

/** The client-error signal analytics.md declares, alongside the product event taxonomy. */
export interface ClientErrorReport {
  kind: "client_error";
  release: string;
  route: string;
  stack?: string;
  correlation_id?: string;
  occurred_at: string;
}

export interface WebTelemetryTransport extends TelemetryTransport {
  sendError(report: ClientErrorReport): Promise<void> | void;
}

export type TelemetrySender = (
  endpoint: string,
  body: string,
) => Promise<boolean> | boolean;

function beaconSender(endpoint: string, body: string): boolean {
  if (typeof navigator === "undefined" || typeof navigator.sendBeacon !== "function") {
    return false;
  }
  return navigator.sendBeacon(endpoint, new Blob([body], { type: "application/json" }));
}

async function fetchSender(endpoint: string, body: string): Promise<boolean> {
  const response = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body,
    keepalive: true,
  });
  return response.ok;
}

/**
 * `navigator.sendBeacon` survives a page unload and is the preferred delivery path; a browser
 * without it falls back to a keepalive fetch. A failed send is not retried: core owns the queue and
 * drops a transport failure rather than growing it without bound.
 */
export function createWebTelemetryTransport(
  endpoint: string | undefined,
  send: TelemetrySender = async (url, body) =>
    beaconSender(url, body) || (await fetchSender(url, body)),
): WebTelemetryTransport {
  const target = endpoint?.trim();

  const deliver = async (body: string): Promise<void> => {
    if (target === undefined || target.length === 0) return;
    await send(target, body);
  };

  return {
    send(event: TelemetryEvent) {
      return deliver(JSON.stringify(event));
    },
    sendError(report: ClientErrorReport) {
      return deliver(JSON.stringify(report));
    },
  };
}

export function resolveAnalyticsEndpoint(): string | undefined {
  const endpoint = process.env.NEXT_PUBLIC_UMBRA_ANALYTICS_URL?.trim();
  return endpoint === undefined || endpoint.length === 0 ? undefined : endpoint;
}
