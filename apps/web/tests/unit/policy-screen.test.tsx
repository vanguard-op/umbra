import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import { PolicyView } from "../../app/(owner)/settings/policy/policy-view";
import type { ScopeNames } from "../../app/(owner)/settings/format";
import { policyRule } from "./settings-fixtures";

const SCOPES: ScopeNames = {
  friendships: { "friendship-1": "Ravi Menon" },
  groups: { "group-1": "Climbing" },
};

function defaults() {
  return [
    policyRule("default-messaging", {
      scopeType: "global",
      actionCategory: "messaging",
      decision: "allow",
    }),
    policyRule("default-scheduling", {
      scopeType: "global",
      actionCategory: "scheduling",
      decision: "allow",
    }),
    policyRule("default-purchases", {
      scopeType: "global",
      actionCategory: "purchases",
      decision: "ask",
    }),
    policyRule("default-data", {
      scopeType: "global",
      actionCategory: "data_sharing",
      decision: "block",
    }),
  ];
}

beforeEach(() => {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("policy (Screen 12; FEAT-005)", () => {
  it("lets the four default decisions own the first view", () => {
    render(
      <PolicyView
        rules={defaults()}
        scopes={SCOPES}
        locale="en-US"
        notice={null}
      />,
    );

    const card = screen.getByRole("region", { name: "When no rule matches" });
    expect(within(card).getByText("Messaging")).toBeInTheDocument();
    expect(within(card).getByText("Purchases")).toBeInTheDocument();
    expect(within(card).getAllByText("Allow")).toHaveLength(2);
    expect(within(card).getByText("Ask first")).toBeInTheDocument();
    expect(within(card).getByText("Block")).toBeInTheDocument();
    expect(screen.getByText("No rules yet.")).toBeInTheDocument();
  });

  it("filters custom rules and offers a way back from a no-match filter", () => {
    render(
      <PolicyView
        rules={[
          ...defaults(),
          policyRule("friend-purchases", {
            scopeType: "relationship",
            scopeId: "friendship-1",
            actionCategory: "purchases",
            decision: "allow",
            spendLimitCents: 5_000,
            quietStart: "22:00",
            quietEnd: "07:00",
          }),
          policyRule("category-scheduling", {
            scopeType: "category",
            actionCategory: "scheduling",
            decision: "block",
          }),
        ]}
        scopes={SCOPES}
        locale="en-US"
        notice={null}
      />,
    );

    expect(
      screen.getByRole("link", { name: /Ravi Menon/ }),
    ).toHaveAttribute("href", "/settings/policy/friend-purchases");
    expect(screen.getByText("Up to $50.00")).toBeInTheDocument();
    expect(screen.getByText("Quiet hours 22:00–07:00")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Data sharing" }));
    expect(screen.getByText("No rules for this action.")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Show all rules" }));
    expect(
      screen.getByRole("link", { name: /Scheduling.*This action only/ }),
    ).toBeInTheDocument();
  });

  it("confirms a saved rule when returning from the editor", () => {
    render(
      <PolicyView
        rules={defaults()}
        scopes={SCOPES}
        locale="en-US"
        notice="saved"
      />,
    );

    expect(screen.getByText("Rule saved.")).toBeInTheDocument();
  });

  it("disables editing while offline and keeps the rules visible", async () => {
    render(
      <PolicyView
        rules={[
          ...defaults(),
          policyRule("friend-purchases", {
            scopeType: "relationship",
            scopeId: "friendship-1",
            actionCategory: "purchases",
            decision: "ask",
          }),
        ]}
        scopes={SCOPES}
        locale="en-US"
        notice={null}
      />,
    );

    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });
    window.dispatchEvent(new Event("offline"));

    expect(await screen.findByText("You're offline")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Ravi Menon/ })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add rule" })).toBeDisabled();
    expect(screen.getByText(/Ravi Menon/)).toBeInTheDocument();
  });
});
