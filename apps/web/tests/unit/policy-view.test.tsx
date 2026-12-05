import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { PolicyView } from "../../app/(owner)/settings/policy/policy-view";
import { policyRule } from "./settings-fixtures";

const NAMES = {
  friendships: { "friendship-1": "Ravi Menon" },
  groups: { "group-1": "Climbing" },
};

function setOnline(online: boolean): void {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: online,
  });
}

afterEach(() => {
  setOnline(true);
});

describe("PolicyView", () => {
  it("puts the default decision per action before the owner's rules", () => {
    render(
      <PolicyView
        rules={[
          policyRule("global-messaging", {
            actionCategory: "messaging",
            decision: "allow",
          }),
          policyRule("friend-purchases", {
            scopeType: "relationship",
            scopeId: "friendship-1",
            actionCategory: "purchases",
            decision: "ask",
            spendLimitCents: 5_000,
            quietStart: "22:00",
            quietEnd: "07:00",
          }),
        ]}
        names={NAMES}
        locale="en-US"
        failed={false}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "When no rule matches" }),
    ).toBeVisible();
    expect(screen.getByText("Ravi Menon")).toBeVisible();
    expect(screen.getByText(/Up to \$50\.00/)).toBeVisible();
    expect(screen.getByText(/Quiet hours 22:00–07:00/)).toBeVisible();
  });

  it("filters the rule rows by action while the default card stays complete", () => {
    render(
      <PolicyView
        rules={[
          policyRule("messaging", { actionCategory: "messaging" }),
          policyRule("purchases", { actionCategory: "purchases" }),
        ]}
        names={NAMES}
        category="purchases"
        locale="en-US"
        failed={false}
      />,
    );

    expect(
      screen.getByRole("link", { name: /Edit rule: Everyone · Purchases/ }),
    ).toBeVisible();
    expect(
      screen.queryByRole("link", { name: /Edit rule: Everyone · Messaging/ }),
    ).toBeNull();
    // The default card still names every action, not only the filtered one.
    expect(screen.getAllByText("Scheduling").length).toBeGreaterThan(0);
  });

  it("offers the add action when no rule exists", () => {
    render(
      <PolicyView rules={[]} names={NAMES} locale="en-US" failed={false} />,
    );

    expect(screen.getByRole("heading", { name: "No rules yet." })).toBeVisible();
    expect(screen.getAllByRole("link", { name: "Add rule" })).toHaveLength(2);
  });

  it("shows an inline error with retry when rules fail to load", () => {
    render(
      <PolicyView rules={[]} names={NAMES} locale="en-US" failed />,
    );

    expect(screen.getByText("Policy could not load.")).toBeVisible();
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/settings/policy",
    );
    expect(
      screen.queryByRole("heading", { name: "When no rule matches" }),
    ).toBeNull();
  });

  it("disables editing and keeps the cached rows when offline", () => {
    setOnline(false);
    render(
      <PolicyView
        rules={[policyRule("messaging", { actionCategory: "messaging" })]}
        names={NAMES}
        locale="en-US"
        failed={false}
      />,
    );

    expect(screen.getByText("You're offline")).toBeVisible();
    expect(screen.getByRole("button", { name: "Add rule" })).toBeDisabled();
    expect(
      screen.queryByRole("link", { name: /Edit rule: Everyone · Messaging/ }),
    ).toBeNull();
    expect(screen.getByText("Everyone")).toBeVisible();
  });

  it("keeps the filter out of the row links when offline", () => {
    setOnline(false);
    render(
      <PolicyView
        rules={[policyRule("purchases", { actionCategory: "purchases" })]}
        names={NAMES}
        locale="en-US"
        failed={false}
      />,
    );

    // The cached rule text stays, but the row is no longer a link and Add is disabled.
    expect(screen.getAllByText("Purchases").length).toBeGreaterThan(0);
    expect(
      screen.queryByRole("link", { name: /Edit rule: Everyone · Purchases/ }),
    ).toBeNull();
    expect(screen.getByText("You're offline")).toBeVisible();
  });
});
