import { describe, expect, it } from "vitest";

import {
  actionCurrency,
  actionRowFor,
  formatActionCost,
  formatMoney,
  isEdited,
  statusLabel,
  statusTone,
} from "../../../app/(owner)/activity/format";
import { actionRecord, actionVersion } from "../activity-fixtures";

describe("purchase amounts and edited actions (Screens 15 and 16)", () => {
  it("formats the purchase amount in the currency the plan carries", () => {
    const action = actionRecord({
      parameters: { merchant: "Café Lumen", amountCents: 2_450, currency: "EUR" },
      costCents: 2_450,
    });

    expect(actionCurrency(action, "en-US")).toBe("EUR");
    expect(actionRowFor(action, "en-US", "Etc/UTC").costLabel).toBe("€24.50");
  });

  it("divides by the currency's own minor unit, not a fixed hundred", () => {
    expect(formatMoney(2_450, "JPY", "en-US")).toBe("¥2,450");
    expect(formatMoney(2_450, "USD", "en-US")).toBe("$24.50");
  });

  it("keeps the locale currency for a category that carries none", () => {
    const action = actionRecord({
      category: "messaging",
      targetService: "email",
      parameters: { recipient: "ravi@example.com", subject: "Dinner", body: "Ten works." },
      costCents: 0,
    });

    expect(actionCurrency(action, "en-GB")).toBe("GBP");
    expect(formatActionCost(0, "en-US")).toBe("No cost");
  });

  it("labels the authenticating status without relying on colour", () => {
    expect(statusLabel("authenticating")).toBe("Authenticating");
    expect(statusTone("authenticating")).toBe("warning");
  });

  it("marks an action edited only when a second version exists", () => {
    const proposed = actionVersion();
    const approved = actionVersion({ versionNumber: 2, source: "approved" });

    expect(isEdited(actionRecord({ versions: [proposed] }))).toBe(false);
    expect(isEdited(actionRecord({ versions: [proposed, approved] }))).toBe(true);
    expect(actionRowFor(actionRecord({ versions: [proposed, approved] }), "en-US", "Etc/UTC").edited).toBe(
      true,
    );
  });
});
