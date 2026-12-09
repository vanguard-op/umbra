import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const confirmMemory = vi.hoisted(() => vi.fn());
const saveMemory = vi.hoisted(() => vi.fn());
const dismissMemory = vi.hoisted(() => vi.fn());
const refresh = vi.hoisted(() => vi.fn());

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

vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh }),
}));

vi.mock("../../app/(owner)/threads/[threadId]/actions", () => ({
  confirmThreadMemory: confirmMemory,
  saveThreadMemory: saveMemory,
  dismissThreadMemory: dismissMemory,
}));

import { MemoryProposals } from "../../app/(owner)/threads/[threadId]/thread-memory";
import {
  memoryRegionFor,
  type MemoryProposalItem,
} from "../../app/(owner)/threads/[threadId]/thread-memory-model";
import type {
  Message,
  ShadowMemory,
} from "../../app/(owner)/threads/[threadId]/thread-types";
import { stubDialogs } from "./dialog-polyfill";

const AT = "2026-12-05T10:00:00.000Z";

function memory(overrides: Partial<MemoryProposalItem> = {}): MemoryProposalItem {
  return {
    id: "memory-1",
    kindLabel: "Preference",
    content: "Does not take meetings before ten.",
    sourceLabel: "10:00 AM",
    ...overrides,
  };
}

function message(overrides: Partial<Message> = {}): Message {
  return {
    id: "m1",
    threadId: "thread-1",
    senderType: "human",
    senderUserId: "me",
    body: "I don't take meetings before ten.",
    disclosureLabel: "You",
    status: "delivered",
    createdAt: AT,
    ...overrides,
  };
}

function reply(memoryOutcome?: Message["memoryOutcome"]): Message {
  return message({
    id: "m2",
    senderType: "shadow",
    senderShadowId: "shadow-1",
    senderUserId: undefined,
    createdAt: "2026-12-05T10:01:00.000Z",
    disclosureLabel: "Umbra",
    memoryOutcome,
  });
}

function storedProposal(): ShadowMemory {
  return {
    id: "memory-1",
    shadowId: "shadow-1",
    kind: "preference",
    content: "Does not take meetings before ten.",
    confidence: 0.9,
    status: "proposed",
    sourceThreadId: "thread-1",
    sourceMessageId: "m1",
    createdAt: AT,
    updatedAt: AT,
  };
}

beforeEach(() => {
  stubDialogs();
  refresh.mockReset();
  confirmMemory.mockReset().mockResolvedValue({ ok: true, data: {} });
  saveMemory.mockReset().mockResolvedValue({ ok: true, data: {} });
  dismissMemory.mockReset().mockResolvedValue({ ok: true, data: {} });
});

describe("memory region (Screen 8 → proposal, Not saved, Limited)", () => {
  it("proposed shows the card and neither note", () => {
    const region = memoryRegionFor({
      isOwnerShadow: true,
      messages: [message(), reply("proposed")],
      memories: [storedProposal()],
      threadId: "thread-1",
    });

    expect(region.proposals).toHaveLength(1);
    expect(region.notice).toBeNull();
  });

  it("nothing_extracted shows only the not-saved note", () => {
    const region = memoryRegionFor({
      isOwnerShadow: true,
      messages: [message(), reply("nothing_extracted")],
      memories: [storedProposal()],
      threadId: "thread-1",
    });

    expect(region.notice).toBe("not_saved");
    expect(region.proposals).toHaveLength(0);
  });

  it("limited shows only the limited notice", () => {
    const region = memoryRegionFor({
      isOwnerShadow: true,
      messages: [message(), reply("limited")],
      memories: [storedProposal()],
      threadId: "thread-1",
    });

    expect(region.notice).toBe("limited");
    expect(region.proposals).toHaveLength(0);
  });

  it("null shows neither note and no card", () => {
    const region = memoryRegionFor({
      isOwnerShadow: true,
      messages: [message(), reply()],
      memories: [storedProposal()],
      threadId: "thread-1",
    });

    expect(region.notice).toBeNull();
    expect(region.proposals).toHaveLength(0);
  });

  it("never turns an empty or failed memory read into a limited reply", () => {
    const region = memoryRegionFor({
      isOwnerShadow: true,
      messages: [message(), reply("proposed")],
      memories: [],
      threadId: "thread-1",
    });

    expect(region.notice).toBeNull();
    expect(region.proposals).toHaveLength(0);
  });

  it("follows the memory's own state when the reply still reports proposed", () => {
    for (const status of ["active", "deleted", "corrected"] as const) {
      const region = memoryRegionFor({
        isOwnerShadow: true,
        messages: [message(), reply("proposed")],
        memories: [{ ...storedProposal(), status }],
        threadId: "thread-1",
      });

      expect(region.notice).toBeNull();
      expect(region.proposals).toHaveLength(0);
    }
  });

  it("ignores a reply the owner never received", () => {
    const held = { ...reply("limited"), status: "held" as const };
    const region = memoryRegionFor({
      isOwnerShadow: true,
      messages: [message(), held],
      memories: [],
      threadId: "thread-1",
    });

    expect(region.notice).toBeNull();
    expect(region.proposals).toHaveLength(0);
  });

  it("never reads the region into a friend conversation", () => {
    const region = memoryRegionFor({
      isOwnerShadow: false,
      messages: [message(), reply("limited")],
      memories: [storedProposal()],
      threadId: "thread-1",
    });

    expect(region.notice).toBeNull();
    expect(region.proposals).toHaveLength(0);
  });
});

describe("memory proposal (Screen 8; FEAT-002)", () => {
  it("shows the kind, statement, source, and the three decisions after the reply", () => {
    render(<MemoryProposals threadId="thread-1" items={[memory()]} />);

    expect(screen.getByText("Memory proposal")).toBeInTheDocument();
    expect(screen.getByText("Preference")).toBeInTheDocument();
    expect(screen.getByText("Does not take meetings before ten.")).toBeInTheDocument();
    expect(screen.getByText("From your message at 10:00 AM.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Confirm" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Dismiss" })).toBeInTheDocument();
  });

  it("becomes Remembered with a link to Shadow Memory when confirmed", async () => {
    render(<MemoryProposals threadId="thread-1" items={[memory()]} />);

    fireEvent.click(screen.getByRole("button", { name: "Confirm" }));

    await waitFor(() =>
      expect(confirmMemory).toHaveBeenCalledWith({
        threadId: "thread-1",
        memoryId: "memory-1",
      }),
    );
    expect(await screen.findByText("Remembered")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View in Shadow Memory" })).toHaveAttribute(
      "href",
      "/settings/memory",
    );
    expect(refresh).toHaveBeenCalled();
  });

  it("keeps the statement proposed with a retry when the decision fails", async () => {
    confirmMemory.mockResolvedValue({
      ok: false,
      failure: { code: "network", status: 0 },
    });
    render(<MemoryProposals threadId="thread-1" items={[memory()]} />);

    fireEvent.click(screen.getByRole("button", { name: "Confirm" }));

    expect(await screen.findByText("That decision did not save.")).toBeInTheDocument();
    expect(screen.getByText("Does not take meetings before ten.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("removes the card when dismissed", async () => {
    render(<MemoryProposals threadId="thread-1" items={[memory()]} />);

    fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));

    await waitFor(() =>
      expect(dismissMemory).toHaveBeenCalledWith({
        threadId: "thread-1",
        memoryId: "memory-1",
      }),
    );
    await waitFor(() =>
      expect(screen.queryByText("Does not take meetings before ten.")).toBeNull(),
    );
  });

  it("edits the statement in a sheet and saves it as remembered", async () => {
    render(<MemoryProposals threadId="thread-1" items={[memory()]} />);

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const sheet = screen.getByRole("dialog", { name: "Edit this memory" });
    fireEvent.change(within(sheet).getByLabelText("Memory"), {
      target: { value: "  Keeps mornings free until ten.  " },
    });
    fireEvent.click(within(sheet).getByRole("button", { name: "Save and confirm" }));

    await waitFor(() =>
      expect(saveMemory).toHaveBeenCalledWith({
        threadId: "thread-1",
        memoryId: "memory-1",
        content: "Keeps mornings free until ten.",
      }),
    );
    expect(await screen.findByText("Remembered")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "View in Shadow Memory" }),
    ).toBeInTheDocument();
  });

  it("counts long content, disables Save, and keeps the sheet open on error", async () => {
    saveMemory.mockResolvedValue({
      ok: false,
      failure: { code: "network", status: 0 },
    });
    render(<MemoryProposals threadId="thread-1" items={[memory()]} />);

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const sheet = screen.getByRole("dialog", { name: "Edit this memory" });
    const field = within(sheet).getByLabelText("Memory");

    fireEvent.change(field, { target: { value: "a".repeat(501) } });
    expect(within(sheet).getByText("501 of 500 characters")).toBeInTheDocument();
    expect(
      within(sheet).getByRole("button", { name: "Save and confirm" }),
    ).toBeDisabled();

    fireEvent.change(field, { target: { value: "Keeps mornings free." } });
    fireEvent.click(within(sheet).getByRole("button", { name: "Save and confirm" }));

    expect(
      await within(sheet).findByText("The change did not save. Your words are still here."),
    ).toBeInTheDocument();
    expect(screen.getByRole("dialog", { name: "Edit this memory" })).toBeInTheDocument();
  });
});
