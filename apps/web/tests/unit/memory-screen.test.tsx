import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryView } from "../../app/(owner)/settings/memory/memory-view";
import type { ShadowMemory } from "../../app/(owner)/settings/format";
import { shadowMemory } from "./settings-fixtures";
import { stubDialogs } from "./dialog-polyfill";

const navigation = vi.hoisted(() => ({ push: vi.fn(), refresh: vi.fn() }));
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

const create = vi.fn();
const update = vi.fn();
const confirm = vi.fn();
const remove = vi.fn();

function renderMemory(memories: readonly ShadowMemory[] = []) {
  return render(
    <MemoryView
      memories={memories}
      locale="en-US"
      timeZone="Europe/Berlin"
      onCreate={create}
      onUpdate={update}
      onConfirm={confirm}
      onDelete={remove}
    />,
  );
}

beforeEach(() => {
  stubDialogs();
  navigation.push.mockReset();
  navigation.refresh.mockReset();
  create.mockReset().mockResolvedValue({ ok: true });
  update.mockReset().mockResolvedValue({ ok: true });
  confirm.mockReset().mockResolvedValue({ ok: true });
  remove.mockReset().mockResolvedValue({ ok: true });
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("shadow memory (Screen 17; FEAT-002)", () => {
  it("explains the empty state and offers the one action", () => {
    renderMemory();

    expect(
      screen.getByRole("heading", { name: "Your shadow has no memory yet." }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add a memory" })).toBeInTheDocument();
  });

  it("groups memories by kind and keeps the statement and source readable", () => {
    renderMemory([
      shadowMemory("memory-1", "Prefers morning calls before nine.", {
        kind: "preference",
        sourceThreadId: "thread-1",
        sourceMessageId: "message-1",
      }),
      shadowMemory("memory-2", "Does not want surprise calls.", {
        kind: "boundary",
        sourceThreadId: null,
        sourceMessageId: null,
      }),
    ]);

    expect(
      screen.getByRole("heading", { name: "Preference", level: 3 }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Boundary", level: 3 }),
    ).toBeInTheDocument();
    expect(screen.getByText("Prefers morning calls before nine.")).toBeInTheDocument();
    expect(screen.getByText("From a conversation")).toBeInTheDocument();
    expect(screen.getByText("No source conversation is linked.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open conversation" })).toHaveAttribute(
      "href",
      "/threads/thread-1",
    );
  });

  it("counts long content and blocks Save above 500 characters", () => {
    renderMemory([shadowMemory("memory-1", "Prefers morning calls.")]);

    fireEvent.click(screen.getByRole("button", { name: /Prefers morning calls/ }));
    const field = screen.getByLabelText("Memory");
    fireEvent.change(field, { target: { value: "a".repeat(501) } });

    expect(screen.getByText("501 of 500 characters")).toBeInTheDocument();
    expect(screen.getByText("Shorten this to 500 characters or fewer.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save memory" })).toBeDisabled();
  });

  it("creates a memory from the add sheet and announces the save", async () => {
    renderMemory();

    fireEvent.click(screen.getByRole("button", { name: "Add a memory" }));
    const dialog = screen.getByRole("dialog", { name: "Add a memory" });
    fireEvent.change(within(dialog).getByLabelText("Kind"), {
      target: { value: "boundary" },
    });
    fireEvent.change(within(dialog).getByLabelText("Memory"), {
      target: { value: "  No calls after eight.  " },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Save memory" }));

    await waitFor(() =>
      expect(create).toHaveBeenCalledWith({
        kind: "boundary",
        content: "No calls after eight.",
      }),
    );
    expect(await screen.findByText("Memory saved.")).toBeInTheDocument();
    expect(navigation.refresh).toHaveBeenCalled();
  });

  it("marks a proposed memory and confirms it from the editor", async () => {
    renderMemory([
      shadowMemory("memory-1", "Prefers morning calls before nine.", {
        status: "proposed",
        sourceThreadId: "thread-1",
        sourceMessageId: "message-1",
      }),
    ]);

    expect(screen.getByText("Proposed")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Prefers morning calls/ }));

    const dialog = screen.getByRole("dialog", { name: "Edit memory" });
    expect(within(dialog).getByRole("button", { name: "Save memory" })).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Confirm memory" }));

    await waitFor(() =>
      expect(confirm).toHaveBeenCalledWith({
        memoryId: "memory-1",
        content: "Prefers morning calls before nine.",
      }),
    );
    expect(await screen.findByText("Memory confirmed.")).toBeInTheDocument();
    expect(navigation.refresh).toHaveBeenCalled();
  });

  it("confirms deletion before removing a memory", async () => {
    renderMemory([shadowMemory("memory-1", "Prefers morning calls.")]);

    fireEvent.click(screen.getByRole("button", { name: /Prefers morning calls/ }));
    fireEvent.click(screen.getByRole("button", { name: "Delete memory" }));

    const dialog = screen.getByRole("dialog", { name: "Delete this memory?" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete memory" }));

    await waitFor(() => expect(remove).toHaveBeenCalledWith("memory-1"));
    expect(await screen.findByText("Memory deleted.")).toBeInTheDocument();
  });

  it("keeps the cached list readable while offline and disables editing", async () => {
    renderMemory([shadowMemory("memory-1", "Prefers morning calls.")]);

    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });
    window.dispatchEvent(new Event("offline"));

    expect(await screen.findByText("You're offline")).toBeInTheDocument();
    expect(screen.getByText("Prefers morning calls.")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /Prefers morning calls/ }),
    ).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add memory" })).toBeDisabled();
  });
});
