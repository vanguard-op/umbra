import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  saveRuleAction: vi.fn(),
  deleteRuleAction: vi.fn(),
  dispatch: vi.fn(),
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push, refresh: mocks.refresh }),
  usePathname: () => "/settings/policy/rule-1",
}));

vi.mock("../../app/(owner)/settings/policy/rule-actions", () => ({
  saveRuleAction: mocks.saveRuleAction,
  deleteRuleAction: mocks.deleteRuleAction,
}));

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch: mocks.dispatch,
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

import { RuleEditorView } from "../../app/(owner)/settings/policy/[ruleId]/rule-editor-view";
import { policyRule } from "./settings-fixtures";

const FRIENDS = [{ id: "friendship-1", name: "Ravi Menon" }];
const GROUPS = [{ id: "group-1", name: "Climbing" }];

beforeEach(() => {
  mocks.saveRuleAction.mockReset().mockResolvedValue({ ok: true });
  mocks.deleteRuleAction.mockReset().mockResolvedValue({ ok: true });
  mocks.dispatch.mockReset();
  mocks.push.mockReset();
  mocks.refresh.mockReset();
});

describe("RuleEditorView", () => {
  it("keeps Save disabled for a new rule until an action is chosen", () => {
    render(
      <RuleEditorView
        rules={[]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    expect(screen.getByRole("button", { name: "Save rule" })).toBeDisabled();

    fireEvent.change(screen.getByLabelText("Action"), {
      target: { value: "messaging" },
    });

    expect(screen.getByRole("button", { name: "Save rule" })).toBeEnabled();
    expect(screen.getByText(/Ask first for Messaging/)).toBeVisible();
  });

  it("updates the summary with the decision control", () => {
    render(
      <RuleEditorView
        rules={[]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    fireEvent.change(screen.getByLabelText("Action"), {
      target: { value: "purchases" },
    });
    fireEvent.click(screen.getByRole("radio", { name: /Block/ }));

    expect(screen.getByText(/Block for Purchases/)).toBeVisible();
  });

  it("marks an incomplete quiet window invalid and blocks Save", () => {
    render(
      <RuleEditorView
        rules={[]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    fireEvent.change(screen.getByLabelText("Action"), {
      target: { value: "messaging" },
    });
    fireEvent.change(screen.getByLabelText("Start"), {
      target: { value: "22:00" },
    });

    expect(
      screen.getAllByText("Enter both times, or leave both empty.").length,
    ).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Save rule" })).toBeDisabled();
  });

  it("explains an overnight window and names the owner's zone", () => {
    render(
      <RuleEditorView
        rules={[]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    expect(screen.getByText(/Europe\/Berlin/)).toBeVisible();
    fireEvent.change(screen.getByLabelText("Start"), {
      target: { value: "22:00" },
    });
    fireEvent.change(screen.getByLabelText("End"), {
      target: { value: "07:00" },
    });

    expect(
      screen.getByText("This window runs overnight and ends the next day."),
    ).toBeVisible();
  });

  it("warns when a narrower rule already wins for the action", () => {
    const rule = policyRule("rule-1", {
      scopeType: "global",
      actionCategory: "messaging",
    });
    const narrower = policyRule("rule-2", {
      scopeType: "relationship",
      scopeId: "friendship-1",
      actionCategory: "messaging",
      decision: "allow",
    });

    render(
      <RuleEditorView
        rule={rule}
        rules={[rule, narrower]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    expect(screen.getByText("A more specific rule wins.")).toBeVisible();
    expect(screen.getByText(/Ravi Menon is more specific for Messaging/)).toBeVisible();
  });

  it("saves the rule and reports the changed policy event", async () => {
    render(
      <RuleEditorView
        rules={[]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    fireEvent.change(screen.getByLabelText("Action"), {
      target: { value: "purchases" },
    });
    fireEvent.click(screen.getByRole("radio", { name: /Allow/ }));
    fireEvent.change(screen.getByLabelText("Spend limit (cents)"), {
      target: { value: "5000" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save rule" }));

    await waitFor(() =>
      expect(mocks.saveRuleAction).toHaveBeenCalledWith({
        ruleId: null,
        scopeType: "global",
        scopeId: null,
        actionCategory: "purchases",
        decision: "allow",
        spendLimitCents: 5_000,
        quietStart: null,
        quietEnd: null,
        clearQuietWindow: false,
        clearSpendLimit: false,
      }),
    );
    expect(mocks.dispatch).toHaveBeenCalledWith("policy_rule_changed", {
      actionCategory: "purchases",
      decision: "allow",
      scopeType: "global",
    });
    expect(mocks.push).toHaveBeenCalledWith("/settings/policy");
  });

  it("clears a saved spend limit when the field is emptied", async () => {
    const rule = policyRule("rule-1", {
      actionCategory: "purchases",
      decision: "ask",
      spendLimitCents: 5_000,
    });

    render(
      <RuleEditorView
        rule={rule}
        rules={[rule]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    fireEvent.change(screen.getByLabelText("Spend limit (cents)"), {
      target: { value: "" },
    });

    expect(
      screen.getByText("Saving with this blank removes the spend limit."),
    ).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Save rule" }));

    await waitFor(() =>
      expect(mocks.saveRuleAction).toHaveBeenCalledWith(
        expect.objectContaining({
          ruleId: "rule-1",
          spendLimitCents: null,
          clearSpendLimit: true,
        }),
      ),
    );
  });

  it("keeps an untouched saved spend limit when the field is unchanged", async () => {
    const rule = policyRule("rule-1", {
      actionCategory: "purchases",
      decision: "allow",
      spendLimitCents: 5_000,
    });

    render(
      <RuleEditorView
        rule={rule}
        rules={[rule]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Save rule" }));

    await waitFor(() =>
      expect(mocks.saveRuleAction).toHaveBeenCalledWith(
        expect.objectContaining({
          ruleId: "rule-1",
          spendLimitCents: 5_000,
          clearSpendLimit: false,
        }),
      ),
    );
  });

  it("marks an emptied saved window as a clear, not an unchanged empty pair", async () => {
    const rule = policyRule("rule-1", {
      scopeType: "relationship",
      scopeId: "friendship-1",
      actionCategory: "scheduling",
      quietStart: "22:00",
      quietEnd: "07:00",
    });

    render(
      <RuleEditorView
        rule={rule}
        rules={[rule]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    fireEvent.change(screen.getByLabelText("Start"), { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("End"), { target: { value: "" } });
    fireEvent.click(screen.getByRole("button", { name: "Save rule" }));

    await waitFor(() =>
      expect(mocks.saveRuleAction).toHaveBeenCalledWith(
        expect.objectContaining({
          quietStart: null,
          quietEnd: null,
          clearQuietWindow: true,
        }),
      ),
    );
  });

  it("deletes an existing rule after a confirmation that names the fallback", async () => {
    const rule = policyRule("rule-1", {
      scopeType: "relationship",
      scopeId: "friendship-1",
      actionCategory: "scheduling",
      decision: "allow",
    });

    render(
      <RuleEditorView
        rule={rule}
        rules={[rule]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Delete rule" }));
    const dialog = screen.getByRole("dialog", { name: "Delete this rule?" });
    expect(within(dialog).getByText(/Ravi Menon/)).toBeVisible();
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete rule" }));

    await waitFor(() => expect(mocks.deleteRuleAction).toHaveBeenCalledWith("rule-1"));
    expect(mocks.dispatch).toHaveBeenCalledWith("policy_rule_changed", {
      actionCategory: "scheduling",
      decision: "allow",
      scopeType: "relationship",
    });
  });

  it("says a missing rule is gone instead of rendering the form", () => {
    render(
      <RuleEditorView
        loadError="missing"
        rules={[]}
        friendships={FRIENDS}
        groups={GROUPS}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    expect(screen.getByText("This rule no longer exists.")).toBeVisible();
    expect(screen.queryByLabelText("Action")).toBeNull();
  });
});
