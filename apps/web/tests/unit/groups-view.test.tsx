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

import { GroupsView } from "../../app/(owner)/friends/groups/groups-view";
import { stubDialogs } from "./dialog-polyfill";

const CREATED = {
  id: "group-2",
  ownerId: "me",
  name: "Neighbors",
  createdAt: "2026-12-09T09:00:00.000Z",
};

beforeEach(() => {
  stubDialogs();
  navigation.push.mockReset();
  Object.defineProperty(window.navigator, "onLine", { configurable: true, value: true });
});

afterEach(() => {
  Object.defineProperty(window.navigator, "onLine", { configurable: true, value: true });
});

describe("Friend Groups (Screen 25; FEAT-005)", () => {
  it("puts each group row and its member count in the first view", () => {
    render(
      <GroupsView
        groups={[
          { id: "group-1", name: "Climbing", memberCount: 3 },
          { id: "group-2", name: "Neighbors", memberCount: 0 },
        ]}
        loadError={false}
        onCreateGroup={vi.fn()}
      />,
    );

    expect(screen.getByRole("link", { name: /Climbing/ })).toHaveAttribute(
      "href",
      "/friends/groups/group-1",
    );
    expect(screen.getByText("3 members")).toBeInTheDocument();
    expect(screen.getByText("No members")).toBeInTheDocument();
  });

  it("shows the empty state and can start a group from it", () => {
    render(
      <GroupsView groups={[]} loadError={false} onCreateGroup={vi.fn()} />,
    );

    expect(screen.getByRole("heading", { name: "No groups yet." })).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Create group" }).length).toBeGreaterThan(0);
  });

  it("keeps the rows visible and only disables creation while offline", async () => {
    render(
      <GroupsView
        groups={[{ id: "group-1", name: "Climbing", memberCount: 3 }]}
        loadError={false}
        onCreateGroup={vi.fn()}
      />,
    );

    Object.defineProperty(window.navigator, "onLine", { configurable: true, value: false });
    window.dispatchEvent(new Event("offline"));

    expect(await screen.findByText("You're offline")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Create group" })).toBeDisabled();
    expect(screen.getByText("Climbing")).toBeInTheDocument();
  });

  it("creates a group from the name sheet and opens its editor", async () => {
    const createGroup = vi.fn().mockResolvedValue({ ok: true, group: CREATED });
    render(
      <GroupsView groups={[]} loadError={false} onCreateGroup={createGroup} />,
    );

    fireEvent.click(screen.getAllByRole("button", { name: "Create group" })[0]);

    const dialog = screen.getByRole("dialog", { name: "Name the group" });
    fireEvent.change(within(dialog).getByLabelText("Group name"), {
      target: { value: " Neighbors " },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Save group" }));

    await waitFor(() => expect(createGroup).toHaveBeenCalledWith({ name: "Neighbors" }));
    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith("/friends/groups/group-2"),
    );
  });

  it("marks a duplicate name inline and keeps Save disabled", async () => {
    render(
      <GroupsView
        groups={[{ id: "group-1", name: "Neighbors", memberCount: 1 }]}
        loadError={false}
        onCreateGroup={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Create group" }));
    const dialog = screen.getByRole("dialog", { name: "Name the group" });
    fireEvent.change(within(dialog).getByLabelText("Group name"), {
      target: { value: "neighbors" },
    });

    expect(
      within(dialog).getByText("You already have a group named Neighbors."),
    ).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Save group" })).toBeDisabled();
  });

  it("marks a name longer than 60 characters and keeps Save disabled", () => {
    render(<GroupsView groups={[]} loadError={false} onCreateGroup={vi.fn()} />);

    fireEvent.click(screen.getAllByRole("button", { name: "Create group" })[0]);
    const dialog = screen.getByRole("dialog", { name: "Name the group" });
    fireEvent.change(within(dialog).getByLabelText("Group name"), {
      target: { value: "x".repeat(61) },
    });

    expect(within(dialog).getByText("Use 60 characters or fewer.")).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Save group" })).toBeDisabled();
  });

  it("shows an inline retry when the groups fail to load", () => {
    render(<GroupsView groups={[]} loadError onCreateGroup={vi.fn()} />);

    expect(screen.getByText("Your groups could not load.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});
