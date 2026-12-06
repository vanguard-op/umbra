import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RuleEditorView } from "../../app/(owner)/settings/policy/[ruleId]/rule-editor-view";
import type { ScopeNames } from "../../app/(owner)/settings/format";
import { policyRule } from "./settings-fixtures";
import { stubDialogs } from "./dialog-polyfill";

const navigation = vi.hoisted(() => ({ push: vi.fn(), refresh: vi.fn() }));
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

const SCOPES: ScopeNames = {
  friendships: { "friendship-1": "Ravi Menon" },
  groups: { "group-1": "Climbing" },
};

const save = vi.fn();
const remove = vi.fn();

function renderEditor(
  overrides: Partial<Parameters<typeof RuleEditorView>[0]> = {},
) {
  return render(
    <RuleEditorView
      rule={null}
      rules={[]}
      scopes={SCOPES}
      timeZone="Europe/Berlin"
      locale="en-US"
      missing={false}
      loadFailed={false}
      retryHref="/settings/policy/new"
      onSave={save}
      onDelete={remove}
      {...overrides}
    />,
  );
}

beforeEach(() => {
  stubDialogs();
  navigation.push.mockReset();
  navigation.refresh.mockReset();
  save.mockReset().mockResolvedValue({ ok: true });
  remove.mockReset().mockResolvedValue({ ok: true });
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("policy rule editor (Screen 13; FEAT-005)", () => {
  it("keeps Save disabled until an action is chosen, then saves the draft", async () => {
    renderEditor();

    expect(screen.getByRole("button", { name: "Save rule" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Scheduling" }));

    expect(screen.getByText("Allow for Scheduling")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save rule" })).toBeEnabled();

    fireEvent.click(screen.getByRole("button", { name: "Save rule" }));

    await waitFor(() =>
      expect(save).toHaveBeenCalledWith({
        ruleId: null,
        scopeType: "global",
        scopeId: null,
        actionCategory: "scheduling",
        decision: "allow",
        spendLimitCents: null,
        quietStart: null,
        quietEnd: null,
        clearQuietWindow: false,
        clearSpendLimit: false,
      }),
    );
    expect(navigation.push).toHaveBeenCalledWith("/settings/policy?saved=1");
  });

  it("classifies an overnight quiet window and still allows Save", async () => {
    renderEditor();
    fireEvent.click(screen.getByRole("button", { name: "Purchases" }));

    fireEvent.change(screen.getByLabelText("Start"), { target: { value: "22:00" } });
    fireEvent.change(screen.getByLabelText("End"), { target: { value: "07:00" } });

    expect(
      screen.getByText("This window runs overnight and ends the next day."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save rule" })).toBeEnabled();

    fireEvent.click(screen.getByRole("button", { name: "Save rule" }));
    await waitFor(() =>
      expect(save).toHaveBeenCalledWith(
        expect.objectContaining({ quietStart: "22:00", quietEnd: "07:00" }),
      ),
    );
  });

  it("marks a half-set quiet window and disables Save", () => {
    renderEditor();
    fireEvent.click(screen.getByRole("button", { name: "Messaging" }));

    fireEvent.change(screen.getByLabelText("Start"), { target: { value: "22:00" } });

    expect(screen.getAllByText("Enter both times, or leave both empty.").length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Save rule" })).toBeDisabled();
  });

  it("warns that a more specific rule wins for the same action", () => {
    renderEditor({
      rules: [
        policyRule("global-scheduling", {
          scopeType: "global",
          actionCategory: "scheduling",
          decision: "allow",
        }),
        policyRule("friend-scheduling", {
          scopeType: "relationship",
          scopeId: "friendship-1",
          actionCategory: "scheduling",
          decision: "ask",
        }),
      ],
    });

    fireEvent.click(screen.getByRole("button", { name: "Scheduling" }));

    expect(screen.getByText("A more specific rule wins.")).toBeInTheDocument();
    expect(
      screen.getByText(/Ravi Menon is more specific for Scheduling/),
    ).toBeInTheDocument();
  });

  it("keeps the entered values when the save fails", async () => {
    save.mockResolvedValue({ ok: false, code: "network" });
    renderEditor();
    fireEvent.click(screen.getByRole("button", { name: "Scheduling" }));

    fireEvent.click(screen.getByRole("button", { name: "Save rule" }));

    expect(await screen.findByText("The rule could not be saved.")).toBeInTheDocument();
    expect(screen.getByText("Allow for Scheduling")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save rule" })).toBeEnabled();
    expect(navigation.push).not.toHaveBeenCalled();
  });

  it("confirms deletion and returns to Policy", async () => {
    renderEditor({
      rule: policyRule("friend-purchases", {
        scopeType: "relationship",
        scopeId: "friendship-1",
        actionCategory: "purchases",
        decision: "ask",
      }),
    });

    fireEvent.click(screen.getByRole("button", { name: "Delete rule" }));
    const dialog = screen.getByRole("dialog", { name: "Delete this rule?" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete rule" }));

    await waitFor(() => expect(remove).toHaveBeenCalledWith("friend-purchases"));
    expect(navigation.push).toHaveBeenCalledWith("/settings/policy?deleted=1");
  });

  it("shows the missing-rule state instead of an empty form", () => {
    renderEditor({ missing: true });

    expect(
      screen.getByRole("heading", { name: "This rule no longer exists." }),
    ).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: "Back to policy" })[0]).toHaveAttribute(
      "href",
      "/settings/policy",
    );
  });
});
