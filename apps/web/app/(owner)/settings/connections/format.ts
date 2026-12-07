/**
 * Presentation helpers for Screen 14 (FEAT-006).
 *
 * A provider card needs one state derived from every grant the owner has for that provider: an
 * active grant wins, and an expired or revoked one becomes Reconnect. Times go through the locale
 * APIs in the owner's zone so the last good time reads correctly.
 */
import type { BadgeTone } from "../../../../components/primitives";
import type { components } from "../../../../lib/api/schema";

import { connectionsCopy } from "../copy";

export type ConnectionView = components["schemas"]["ConnectionView"];
export type Provider = ConnectionView["provider"];
export type ProviderState = "connected" | "reconnect" | "disconnected";

export const PROVIDERS: readonly Provider[] = ["google", "microsoft", "stripe"];

export interface ProviderCardData {
  readonly provider: Provider;
  readonly label: string;
  readonly state: ProviderState;
  readonly status: ConnectionView["status"] | null;
  readonly connectionId: string | null;
  readonly scopes: readonly string[];
  readonly connectedLabel: string | null;
  readonly revokedLabel: string | null;
}

export function providerLabel(provider: Provider): string {
  return connectionsCopy.providers[provider];
}

export function providerStateTone(state: ProviderState, status: ConnectionView["status"] | null): BadgeTone {
  if (state === "connected") return "success";
  if (state === "reconnect") return status === "error" ? "danger" : "warning";
  return "neutral";
}

export function providerStateLabel(state: ProviderState): string {
  if (state === "connected") return connectionsCopy.state.connected;
  if (state === "reconnect") return connectionsCopy.state.reconnect;
  return connectionsCopy.state.disconnected;
}

const SCOPE_LABELS: readonly { readonly match: RegExp; readonly label: string }[] = [
  { match: /calendar/iu, label: connectionsCopy.scopes.calendar },
  { match: /(gmail|mail|outlook)/iu, label: connectionsCopy.scopes.mail },
  { match: /contacts/iu, label: connectionsCopy.scopes.contacts },
  { match: /(userinfo|user\.read|profile|openid)/iu, label: connectionsCopy.scopes.profile },
  { match: /(payment|charge|card)/iu, label: connectionsCopy.scopes.payments },
  { match: /refund/iu, label: connectionsCopy.scopes.refunds },
];

/** The grant string is space separated; an unknown scope is shown as the provider names it. */
export function scopesOf(connection: ConnectionView): string[] {
  return connection.scopes
    .trim()
    .split(/\s+/u)
    .filter((scope) => scope.length > 0);
}

export function scopeLabel(scope: string): string {
  const match = SCOPE_LABELS.find((candidate) => candidate.match.test(scope));
  return match === undefined ? scope : match.label;
}

/**
 * One line per capability. Stripe grants several scopes that name the same capability, so the
 * labels are de-duplicated after mapping; order follows the grant and distinct labels stay.
 */
export function scopeLabels(scopes: readonly string[]): string[] {
  const labels: string[] = [];
  for (const scope of scopes) {
    const label = scopeLabel(scope);
    if (!labels.includes(label)) labels.push(label);
  }
  return labels;
}

function formatter(
  locale: string,
  timeZone: string,
  options: Intl.DateTimeFormatOptions,
): Intl.DateTimeFormat {
  try {
    return new Intl.DateTimeFormat(locale, { ...options, timeZone });
  } catch {
    return new Intl.DateTimeFormat(locale, options);
  }
}

function formatDateTime(iso: string, locale: string, timeZone: string): string {
  const time = Date.parse(iso);
  if (!Number.isFinite(time)) return "";
  return formatter(locale, timeZone, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(time));
}

function newestFirst(items: readonly ConnectionView[]): ConnectionView[] {
  return [...items].sort(
    (first, second) => Date.parse(second.connectedAt) - Date.parse(first.connectedAt),
  );
}

/**
 * One card per provider in a fixed order. A provider with no grant still renders so the owner can
 * connect it; a provider with only expired or revoked grants renders Reconnect.
 */
export function providerCardsFor(
  connections: readonly ConnectionView[],
  locale: string,
  timeZone: string,
): ProviderCardData[] {
  return PROVIDERS.map((provider) => {
    const owned = newestFirst(
      connections.filter((connection) => connection.provider === provider),
    );
    const active = owned.find((connection) => connection.status === "active");
    const chosen = active ?? owned[0];

    if (chosen === undefined) {
      return {
        provider,
        label: providerLabel(provider),
        state: "disconnected",
        status: null,
        connectionId: null,
        scopes: [],
        connectedLabel: null,
        revokedLabel: null,
      };
    }

    const connectedLabel =
      chosen.connectedAt.length === 0
        ? null
        : connectionsCopy.connectedAt(
            formatDateTime(chosen.connectedAt, locale, timeZone),
          );
    const revokedLabel =
      chosen.revokedAt === undefined || chosen.revokedAt.length === 0
        ? null
        : connectionsCopy.revokedAt(
            formatDateTime(chosen.revokedAt, locale, timeZone),
          );

    return {
      provider,
      label: providerLabel(provider),
      state: chosen.status === "active" ? "connected" : "reconnect",
      status: chosen.status,
      connectionId: chosen.id,
      scopes: scopesOf(chosen),
      connectedLabel,
      revokedLabel,
    };
  });
}
