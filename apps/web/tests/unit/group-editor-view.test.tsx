import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const navigation = vi.hoisted(() => ({ push: vi.fn(), refresh: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => navigation }));
vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...rest
  }: { href: string; children: ReactNode } & Record<string, unknown>) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

import {
  GroupEditorView,
  type GroupEditorViewProps,
} from "../../app/(owner)/friends/groups/[groupId]/group-editor-view";
import { stubDialogs } from "./dialog-polyfill";

const GROUP = { id: "group-1", name: "Climbing" };

function renderEditor(overrides: Partial<GroupEditorViewProps> = {}) {
  const props: GroupEditorViewProps = {
    group: GROUP,
    members: [
      { userId: "them", name: "Mira Chen", connected: true },
      { userId: "gone", name: null, connected: false },
    ],
    acceptedFriends: [
      { userId: "them", name: "Mira Chen" },
      { userId: "new", name: "Ravi Menon" },
    ],
    otherGroups: [{ id: "group-2", name: "Neighbors" }],
    groupRuleCount: 2,
    missing: false,
    loadFailed: false,
    retryHref: "/friends/groups/group-1",
    onRename: vi.fn().mockResolvedValue({
      ok: true,
      group: { ...GROUP, name: "Family" },
    }),
    onAddMember: vi.fn().mockResolvedValue({ ok: true }),
    onRemoveMember: vi.fn().mockResolvedValue({ ok: true }),
    onDelete: vi.fn().mockResolvedValue({ ok: true }),
    ...overrides,
  };
  return { props, ...render(<GroupEditorView {...props} />) };
}

beforeEach(() => {
  stubDialogs();
  navigation.push.mockReset();
  navigation.refresh.mockReset();
  Object.defineProperty(window.navigator, "onLine", { configurable: true, value: true });
});

afterEach(() => {
  Object.defineProperty(window.navigator, "onLine", { configurable: true, value: true });
});

describe("Group Editor (Screen 26; FEAT-005)", () => {
  it("lets the member list and its connection states own the screen", () => {
    renderEditor();

    expect(screen.getByText("Mira Chen")).toBeInTheDocument();
    expect(screen.getByText("Former friend")).toBeInTheDocument();
    expect(screen.queryByText("Sam Ortiz")).not.toBeInTheDocument();
    expect(screen.getByText("Accepted friend")).toBeInTheDocument();
    expect(screen.getByText("Not connected")).toBeInTheDocument();
    expect(screen.getByText("Their rules wait for a new friendship.")).toBeInTheDocument();
  });

  it("explains an empty group and offers Add member", () => {
    renderEditor({ members: [] });

    expect(screen.getByRole("heading", { name: "No one in this group yet." })).toBeInTheDocument();
    expect(
      screen.getByText("Its rules govern no one until you add an accepted friend."),
    ).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Add member" }).length).toBeGreaterThan(0);
  });

  it("saves a renamed group", async () => {
    const { props } = renderEditor();

    fireEvent.change(screen.getByLabelText("Group name"), {
      target: { value: " Family " },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save name" }));

    await waitFor(() =>
      expect(props.onRename).toHaveBeenCalledWith({
        groupId: "group-1",
        name: "Family",
      }),
    );
    expect(navigation.refresh).toHaveBeenCalled();
  });

  it("marks a duplicate sibling name inline and disables Save", () => {
    renderEditor();

    fireEvent.change(screen.getByLabelText("Group name"), {
      target: { value: "neighbors" },
    });

    expect(
      screen.getByText("You already have a group named Neighbors."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save name" })).toBeDisabled();
  });

  it("marks an over-long name inline and disables Save", () => {
    renderEditor();

    fireEvent.change(screen.getByLabelText("Group name"), {
      target: { value: "x".repeat(61) },
    });

    expect(screen.getByText("Use 60 characters or fewer.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save name" })).toBeDisabled();
  });

  it("adds an accepted friend who is not already in the group", async () => {
    const { props } = renderEditor();

    fireEvent.click(screen.getByRole("button", { name: "Add member" }));
    const sheet = screen.getByRole("dialog", { name: "Add a member" });
    expect(within(sheet).queryByText("Mira Chen")).not.toBeInTheDocument();
    fireEvent.click(within(sheet).getByRole("button", { name: "Add Ravi Menon" }));

    await waitFor(() =>
      expect(props.onAddMember).toHaveBeenCalledWith({
        groupId: "group-1",
        userId: "new",
      }),
    );
  });

  it("says when every accepted friend is already in the group", () => {
    renderEditor({
      acceptedFriends: [{ userId: "them", name: "Mira Chen" }],
      members: [{ userId: "them", name: "Mira Chen", connected: true }],
    });

    fireEvent.click(screen.getByRole("button", { name: "Add member" }));
    const sheet = screen.getByRole("dialog", { name: "Add a member" });

    expect(
      within(sheet).getByText("Every accepted friend is already in this group."),
    ).toBeInTheDocument();
    expect(within(sheet).getAllByRole("button", { name: "Close" }).length).toBeGreaterThan(0);
  });

  it("keeps a former friend removable without exposing a name", async () => {
    const { props } = renderEditor();

    const remove = screen.getByRole("button", { name: "Remove Former friend" });
    expect(remove).toBeEnabled();
    fireEvent.click(remove);

    await waitFor(() =>
      expect(props.onRemoveMember).toHaveBeenCalledWith({
        groupId: "group-1",
        userId: "gone",
      }),
    );
    expect(navigation.refresh).toHaveBeenCalled();
    expect(
      await screen.findByText("Former friend was removed from the group."),
    ).toBeInTheDocument();
  });

  it("lowers the member count when the refreshed list no longer holds a former friend", () => {
    const { props, rerender } = renderEditor();

    expect(screen.getByText("2 members")).toBeInTheDocument();

    rerender(
      <GroupEditorView
        {...props}
        members={[{ userId: "them", name: "Mira Chen", connected: true }]}
      />,
    );

    expect(screen.getByText("1 member")).toBeInTheDocument();
    expect(screen.queryByText("Former friend")).not.toBeInTheDocument();
  });

  it("removes one member", async () => {
    const { props } = renderEditor();

    fireEvent.click(screen.getByRole("button", { name: "Remove Mira Chen" }));

    await waitFor(() =>
      expect(props.onRemoveMember).toHaveBeenCalledWith({
        groupId: "group-1",
        userId: "them",
      }),
    );
  });

  it("names the memberships and rules before deleting, then returns to the list", async () => {
    const { props } = renderEditor();

    fireEvent.click(screen.getByRole("button", { name: "Delete group" }));
    const dialog = screen.getByRole("dialog", { name: "Delete Climbing?" });

    expect(
      within(dialog).getByText(
        "Deleting Climbing removes 2 memberships and the group itself. 2 group-scoped rules are removed with it. Those rules stop applying to the people in the group.",
      ),
    ).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Delete group" }));

    await waitFor(() => expect(props.onDelete).toHaveBeenCalledWith("group-1"));
    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith("/friends/groups"),
    );
  });

  it("keeps the dialog open and explains a failed delete", async () => {
    const { props } = renderEditor({
      onDelete: vi.fn().mockResolvedValue({ ok: false, code: "offline" }),
    });

    fireEvent.click(screen.getByRole("button", { name: "Delete group" }));
    const dialog = screen.getByRole("dialog", { name: "Delete Climbing?" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete group" }));

    await waitFor(() => expect(props.onDelete).toHaveBeenCalled());
    expect(
      await within(dialog).findByText("The group could not be deleted. Nothing changed."),
    ).toBeInTheDocument();
    expect(dialog).toHaveAttribute("open");
  });

  it("disables editing while offline and keeps the group visible", async () => {
    renderEditor();

    Object.defineProperty(window.navigator, "onLine", { configurable: true, value: false });
    window.dispatchEvent(new Event("offline"));

    expect(await screen.findByText("You're offline")).toBeInTheDocument();
    expect(screen.getByLabelText("Group name")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Add member" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Delete group" })).toBeDisabled();
  });

  it("shows the missing-group state instead of an empty editor", () => {
    renderEditor({ group: null, missing: true });

    expect(
      screen.getByRole("heading", { name: "This group no longer exists." }),
    ).toBeInTheDocument();
  });
});
