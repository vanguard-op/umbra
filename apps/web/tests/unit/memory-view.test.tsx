import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  createMemoryAction: vi.fn(),
  updateMemoryAction: vi.fn(),
  deleteMemoryAction: vi.fn(),
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push, refresh: mocks.refresh }),
  usePathname: () => "/settings/memory",
}));

vi.mock("../../app/(owner)/settings/memory/memory-actions", () => ({
  createMemoryAction: mocks.createMemoryAction,
  updateMemoryAction: mocks.updateMemoryAction,
  deleteMemoryAction: mocks.deleteMemoryAction,
}));

import { MemoryView } from "../../app/(owner)/settings/memory/memory-view";
import { shadowMemory } from "./settings-fixtures";

function setOnline(online: boolean): void {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: online,
  });
}

beforeEach(() => {
  setOnline(true);
  mocks.createMemoryAction.mockReset().mockResolvedValue({ ok: true });
  mocks.updateMemoryAction.mockReset().mockResolvedValue({ ok: true });
  mocks.deleteMemoryAction.mockReset().mockResolvedValue({ ok: true });
  mocks.push.mockReset();
  mocks.refresh.mockReset();
});

describe("MemoryView", () => {
  it("shows the statement and its source, and hides the source link when removed", () => {
    render(
      <MemoryView
        memories={[
          shadowMemory("memory-1", "Prefers morning calls", {
            sourceThreadId: "thread-1",
            sourceMessageId: "message-1",
          }),
          shadowMemory("memory-2", "Has a standing Friday plan", {
            sourceThreadId: null,
            sourceMessageId: null,
          }),
        ]}
        failed={false}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    expect(screen.getByText("Prefers morning calls")).toBeVisible();
    expect(screen.getByText("Has a standing Friday plan")).toBeVisible();
    expect(screen.getAllByText("From a conversation")).toHaveLength(1);
    expect(screen.getAllByText("Preference")).toHaveLength(2);
  });

  it("blocks a statement longer than 500 characters", () => {
    render(
      <MemoryView memories={[]} failed={false} locale="en-US" timeZone="Europe/Berlin" />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Add a memory" }));
    fireEvent.change(screen.getByLabelText("Memory"), {
      target: { value: "a".repeat(501) },
    });

    expect(screen.getByText("Shorten this to 500 characters or fewer.")).toBeVisible();
    expect(screen.getByText("501 of 500 characters")).toBeVisible();
    expect(screen.getByRole("button", { name: "Save memory" })).toBeDisabled();
  });

  it("creates a memory directly from the sheet", async () => {
    render(
      <MemoryView memories={[]} failed={false} locale="en-US" timeZone="Europe/Berlin" />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Add a memory" }));
    fireEvent.change(screen.getByLabelText("Kind"), { target: { value: "boundary" } });
    fireEvent.change(screen.getByLabelText("Memory"), {
      target: { value: "Do not call before nine." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save memory" }));

    await waitFor(() =>
      expect(mocks.createMemoryAction).toHaveBeenCalledWith({
        kind: "boundary",
        content: "Do not call before nine.",
      }),
    );
    expect(await screen.findByText("Memory saved.")).toBeVisible();
    expect(mocks.refresh).toHaveBeenCalled();
  });

  it("edits the statement and confirms a deletion with its effect explained", async () => {
    render(
      <MemoryView
        memories={[shadowMemory("memory-1", "Prefers morning calls")]}
        failed={false}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    fireEvent.click(
      screen.getByRole("button", { name: /Prefers morning calls/ }),
    );
    fireEvent.change(screen.getByLabelText("Memory"), {
      target: { value: "Prefers calls after ten." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save memory" }));

    await waitFor(() =>
      expect(mocks.updateMemoryAction).toHaveBeenCalledWith({
        memoryId: "memory-1",
        content: "Prefers calls after ten.",
      }),
    );

    fireEvent.click(
      screen.getByRole("button", { name: /Prefers morning calls/ }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Delete memory" }));
    expect(
      screen.getByText(/leaves retrieval within seven days/),
    ).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Delete memory" }));

    await waitFor(() =>
      expect(mocks.deleteMemoryAction).toHaveBeenCalledWith("memory-1"),
    );
  });

  it("disables editing while offline and keeps the cached list", () => {
    setOnline(false);
    render(
      <MemoryView
        memories={[shadowMemory("memory-1", "Prefers morning calls")]}
        failed={false}
        locale="en-US"
        timeZone="Europe/Berlin"
      />,
    );

    expect(screen.getByText("You're offline")).toBeVisible();
    expect(screen.getByRole("button", { name: "Add memory" })).toBeDisabled();
    expect(
      screen.getByRole("button", { name: /Prefers morning calls/ }),
    ).toBeDisabled();
  });

  it("shows the load error with retry", () => {
    render(
      <MemoryView memories={[]} failed locale="en-US" timeZone="Europe/Berlin" />,
    );

    expect(screen.getByText("Memory could not load.")).toBeVisible();
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/settings/memory",
    );
  });
});
