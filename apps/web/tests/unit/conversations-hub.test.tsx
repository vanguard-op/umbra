import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";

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
  useRouter: () => ({ refresh: vi.fn() }),
}));

import { ConversationsView } from "../../app/(owner)/home/conversations-view";
import type { ShadowRowView } from "../../app/(owner)/home/shadow-row";
import type { ThreadRowData } from "../../app/(owner)/home/thread-row";

const talkToShadow = async () => ({ status: "idle" as const, message: "" });

function row(name: string, href: string): ThreadRowData {
  return {
    href,
    name,
    preview: "Saturday at ten works for both of us.",
    timeLabel: "2 hours ago",
    timeIso: "2026-12-05T10:00:00.000Z",
    status: "active",
    statusLabel: "In progress",
    statusTone: null,
    waiting: false,
    decision: null,
    spawnedLabel: null,
    ariaLabel: `Open conversation with ${name}. In progress.`,
  };
}

function shadow(overrides: Partial<ShadowRowView> = {}): ShadowRowView {
  return {
    shadowName: "Aster",
    href: "/threads/thread-shadow?focus=intent",
    state: "quiet",
    stateLabel: "All quiet",
    detail: "Nothing is waiting on you.",
    timeLabel: "2 hours ago",
    timeIso: "2026-12-05T10:00:00.000Z",
    error: false,
    ...overrides,
  };
}

function renderConversations(
  shadowRow: ShadowRowView,
  rows: readonly ThreadRowData[] = [row("Mira Chen", "/threads/mira")],
) {
  return render(
    <ConversationsView
      rows={rows}
      shadow={shadowRow}
      onTalkToShadow={talkToShadow}
      loadError={false}
    />,
  );
}

describe("Conversations pinned shadow row (Screen 7 → Shadow row; Flow 12)", () => {
  it("reads quiet when nothing waits and still opens the intent composer", () => {
    renderConversations(shadow());

    expect(screen.getByText("All quiet")).toBeInTheDocument();
    expect(screen.getByText("Nothing is waiting on you.")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /Open your conversation with Aster/ }),
    ).toHaveAttribute("href", "/threads/thread-shadow?focus=intent");
  });

  it("reads waiting and names the shadow reply", () => {
    renderConversations(
      shadow({
        state: "waiting",
        stateLabel: "Waiting on you",
        detail: "A reply from Aster is waiting on you.",
      }),
    );

    expect(screen.getByText("Waiting on you")).toBeInTheDocument();
    expect(
      screen.getByText("A reply from Aster is waiting on you."),
    ).toBeInTheDocument();
  });

  it("reads waiting and names the approval a spawned thread carries", () => {
    renderConversations(
      shadow({
        state: "waiting",
        stateLabel: "Waiting on you",
        detail: "An approval for Jonas Meyer is waiting on you.",
      }),
    );

    expect(
      screen.getByText("An approval for Jonas Meyer is waiting on you."),
    ).toBeInTheDocument();
  });

  it("reads proposal and names the friend the proposal waits on", () => {
    renderConversations(
      shadow({
        state: "proposal",
        stateLabel: "Proposal",
        detail: "A conversation with Jonas Meyer is waiting for your decision.",
      }),
    );

    expect(screen.getByText("Proposal")).toBeInTheDocument();
    expect(
      screen.getByText(
        "A conversation with Jonas Meyer is waiting for your decision.",
      ),
    ).toBeInTheDocument();
  });

  it("keeps the shadow name and a retry when the shadow read fails", () => {
    renderConversations(shadow({ error: true }));

    expect(screen.getByText("Aster")).toBeInTheDocument();
    expect(screen.getByText("Your shadow could not load.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("marks a friend thread the shadow opened from a proposal", () => {
    renderConversations(shadow(), [
      { ...row("Mira Chen", "/threads/mira"), spawnedLabel: "Opened by Aster" },
    ]);

    expect(screen.getByText("Opened by Aster")).toBeInTheDocument();
  });

  it("separates the friend threads under With friends, never as a type picker", () => {
    renderConversations(shadow());

    expect(screen.getByRole("heading", { name: "With friends" })).toBeInTheDocument();
    expect(screen.getByText("Mira Chen")).toBeInTheDocument();
    expect(screen.queryByRole("radio")).toBeNull();
    expect(screen.queryByRole("combobox")).toBeNull();
  });
});
