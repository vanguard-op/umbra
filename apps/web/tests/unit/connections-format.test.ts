import { describe, expect, it } from "vitest";

import {
  providerCardsFor,
  providerStateLabel,
  providerStateTone,
  scopeLabel,
  scopeLabels,
  scopesOf,
} from "../../app/(owner)/settings/connections/format";
import type { components } from "../../lib/api/schema";

type ConnectionView = components["schemas"]["ConnectionView"];

function connection(overrides: Partial<ConnectionView> = {}): ConnectionView {
  return {
    id: "connection-1",
    userId: "user-owner",
    provider: "google",
    scopes:
      "https://www.googleapis.com/auth/calendar.events https://www.googleapis.com/auth/gmail.modify",
    status: "active",
    connectedAt: "2026-12-01T09:00:00.000Z",
    ...overrides,
  };
}

describe("connection provider cards (Screen 14)", () => {
  it("keeps one card per provider in a fixed order", () => {
    const cards = providerCardsFor([connection()], "en-US", "Etc/UTC");

    expect(cards.map((card) => card.provider)).toEqual(["google", "microsoft", "stripe"]);
    expect(cards[0]?.state).toBe("connected");
    expect(cards[1]?.state).toBe("disconnected");
    expect(cards[2]?.state).toBe("disconnected");
  });

  it("prefers an active grant over an older revoked one", () => {
    const cards = providerCardsFor(
      [
        connection({
          id: "old",
          status: "revoked",
          connectedAt: "2026-11-01T09:00:00.000Z",
          revokedAt: "2026-11-10T09:00:00.000Z",
        }),
        connection({
          id: "current",
          status: "active",
          connectedAt: "2026-12-01T09:00:00.000Z",
        }),
      ],
      "en-US",
      "Etc/UTC",
    );

    expect(cards[0]?.connectionId).toBe("current");
    expect(cards[0]?.state).toBe("connected");
  });

  it("shows Reconnect for an expired or revoked grant", () => {
    const expired = providerCardsFor(
      [connection({ status: "error" })],
      "en-US",
      "Etc/UTC",
    )[0];
    const revoked = providerCardsFor(
      [
        connection({
          status: "revoked",
          revokedAt: "2026-12-02T09:00:00.000Z",
        }),
      ],
      "en-US",
      "Etc/UTC",
    )[0];

    expect(expired?.state).toBe("reconnect");
    expect(expired?.status).toBe("error");
    expect(expired?.connectedLabel).toContain("Connected");
    expect(revoked?.revokedLabel).toContain("Access ended");
  });

  it("splits the scope string and names known grants", () => {
    const [card] = providerCardsFor([connection()], "en-US", "Etc/UTC");

    expect(card?.scopes).toHaveLength(2);
    expect(card?.scopes.map(scopeLabel)).toEqual([
      "Calendar: read and create events",
      "Mail: read and send messages",
    ]);
    expect(scopesOf(connection({ scopes: "  one   two  " }))).toEqual(["one", "two"]);
    expect(scopeLabel("custom.scope")).toBe("custom.scope");
  });

  it("renders one line per capability when Stripe grants several scopes", () => {
    const scopes = [
      "stripe.payment_method.read",
      "stripe.charge",
      "stripe.refund",
    ];

    expect(scopeLabels(scopes)).toEqual([
      "Payments: read the saved payment method and charge an allowed amount",
      "Refunds: return a charged amount to the original payment method",
    ]);
  });

  it("keeps distinct unknown scopes in grant order", () => {
    expect(
      scopeLabels(["custom.one", "custom.two", "custom.one"]),
    ).toEqual(["custom.one", "custom.two"]);
  });

  it("describes the states in words beside the tone", () => {
    expect(providerStateLabel("connected")).toBe("Connected");
    expect(providerStateLabel("reconnect")).toBe("Reconnect needed");
    expect(providerStateTone("reconnect", "error")).toBe("danger");
    expect(providerStateTone("reconnect", "revoked")).toBe("warning");
  });
});
