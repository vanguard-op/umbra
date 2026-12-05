/**
 * Console telemetry dispatch (analytics.md; EVT-026, EVT-032).
 *
 * The admin API already emits the domain events; the console emits only the
 * client-side error and route timing signals analytics.md declares. Every
 * property is allowlisted: message bodies, case detail, case notes, and audit
 * reasons are dropped before a payload is built (C-002 sensitive fields).
 */

export const ADMIN_EVENT_ALLOWLIST = [
  "route",
  "status",
  "category",
  "count",
  "durationMs",
  "correlationId",
] as const;

export type AdminEventProperty = (typeof ADMIN_EVENT_ALLOWLIST)[number];

export type AdminEventName = "admin_client_error" | "admin_route_timing";

export interface AdminEvent {
  name: AdminEventName;
  properties: Partial<Record<AdminEventProperty, string | number>>;
}

function resolveEndpoint(): string | undefined {
  const endpoint = process.env.NEXT_PUBLIC_UMBRA_ANALYTICS_URL?.trim();
  return endpoint === undefined || endpoint.length === 0 ? undefined : endpoint;
}

/** Builds an event carrying only allowlisted properties, or null when nothing survives. */
export function buildAdminEvent(
  name: AdminEventName,
  properties: Record<string, unknown>,
): AdminEvent | null {
  const allowed: Partial<Record<AdminEventProperty, string | number>> = {};
  for (const key of ADMIN_EVENT_ALLOWLIST) {
    const value = properties[key];
    if (typeof value === "string" || typeof value === "number") allowed[key] = value;
  }
  if (Object.keys(allowed).length === 0) return null;
  return { name, properties: allowed };
}

/** Sends one allowlisted event; a deployment without a collector drops it. */
export async function emitAdminEvent(
  name: AdminEventName,
  properties: Record<string, unknown>,
  fetchImpl: typeof globalThis.fetch = globalThis.fetch,
): Promise<void> {
  const endpoint = resolveEndpoint();
  if (endpoint === undefined) return;
  const event = buildAdminEvent(name, properties);
  if (event === null) return;
  try {
    await fetchImpl(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...event, occurred_at: new Date().toISOString() }),
      keepalive: true,
    });
  } catch {
    // Analytics never blocks a staff action.
  }
}
