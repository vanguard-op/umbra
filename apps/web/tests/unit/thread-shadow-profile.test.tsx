import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

import type { Block, ThreadDetail } from "../../app/(owner)/threads/[threadId]/thread-types";

const report = vi.hoisted(() => vi.fn());
const blockPerson = vi.hoisted(() => vi.fn());
const unblockPerson = vi.hoisted(() => vi.fn());
const withdraw = vi.hoisted(() => vi.fn());
const dispatch = vi.hoisted(() => vi.fn());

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

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch,
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

vi.mock("../../app/(owner)/threads/[threadId]/actions", () => ({
  sendThreadMessage: vi.fn(),
  setThreadPaused: vi.fn(),
  takeOverThread: vi.fn(),
  decideThreadApproval: vi.fn(),
  submitThreadReport: report,
  withdrawThreadConsent: withdraw,
  blockThreadPerson: blockPerson,
  unblockThreadPerson: unblockPerson,
  confirmThreadMemory: vi.fn(),
  saveThreadMemory: vi.fn(),
  dismissThreadMemory: vi.fn(),
}));

import { ThreadScreen } from "../../app/(owner)/threads/[threadId]/thread-screen";

const AT = "2026-12-05T10:00:00.000Z";

const BLOCK: Block = {
  id: "block-1",
  userId: "me",
  blockedUserId: "them",
  createdAt: "2026-12-03T09:00:00.000Z",
};

function shadow(id: string, userId: string, name: string) {
  return {
    id,
    userId,
    name,
    tone: "plain" as const,
    formality: "neutral" as const,
    replyLength: "balanced" as const,
    emojiUse: "sparing" as const,
    status: "active" as const,
    modelVersion: "test-model",
    createdAt: "2026-12-01T10:00:00.000Z",
  };
}

function threadDetail(ownerShadow = false): ThreadDetail {
  if (ownerShadow) {
    return {
      thread: {
        id: "thread-shadow",
        kind: "owner_shadow",
        status: "active",
        pauseCauses: [],
        pausedByUserId: null,
        pausedAt: null,
        disclosureState: "acknowledged",
        createdAt: "2026-12-01T10:00:00.000Z",
        lastMessageAt: AT,
      },
      participants: [
        {
          id: "p1",
          threadId: "thread-shadow",
          userId: "me",
          role: "owner",
          joinedAt: "2026-12-01T10:00:00.000Z",
        },
      ],
      users: [{ id: "me", displayName: "Dana Whitfield" }],
      shadows: [shadow("shadow-1", "me", "Umbra")],
    };
  }

  return {
    thread: {
      id: "thread-1",
      kind: "shadow_shadow",
      status: "active",
      pauseCauses: [],
      pausedByUserId: null,
      pausedAt: null,
      disclosureState: "acknowledged",
      createdAt: "2026-12-01T10:00:00.000Z",
      lastMessageAt: AT,
    },
    participants: [
      {
        id: "p1",
        threadId: "thread-1",
        userId: "me",
        role: "owner",
        joinedAt: "2026-12-01T10:00:00.000Z",
      },
    ],
    users: [
      { id: "me", displayName: "Dana Whitfield" },
      { id: "them", displayName: "Mira Chen" },
    ],
    shadows: [shadow("shadow-1", "me", "Umbra"), shadow("shadow-2", "them", "Wren")],
  };
}

interface RenderOptions {
  ownerShadow?: boolean;
  consent?: "none" | "one_time" | "persistent";
  friendshipStatus?: "accepted" | "revoked";
  block?: Block | null;
  contactUnavailable?: boolean;
  profileError?: boolean;
}

function renderThread(options: RenderOptions = {}) {
  const ownerShadow = options.ownerShadow === true;
  return render(
    <ThreadScreen
      thread={threadDetail(ownerShadow)}
      messages={[]}
      heldMessages={[]}
      approval={null}
      friendship={
        ownerShadow
          ? null
          : {
              id: "friendship-1",
              status: options.friendshipStatus ?? "accepted",
              shadowConsent: options.consent ?? "persistent",
            }
      }
      block={options.block ?? null}
      contactUnavailable={options.contactUnavailable ?? false}
      currentUserId="me"
      locale="en-US"
      timeZone="Etc/UTC"
      initialNow={AT}
      messagesError={false}
      approvalsError={false}
      friendshipError={false}
      profileError={options.profileError ?? false}
    />,
  );
}

function openProfile(name: RegExp) {
  fireEvent.click(screen.getByRole("button", { name }));
  return screen.getByRole("dialog", { name: (content: string) => content.length > 0 });
}

beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function showModal(this: HTMLDialogElement) {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function close(this: HTMLDialogElement) {
    this.removeAttribute("open");
  };
});

beforeEach(() => {
  for (const action of [report, blockPerson, unblockPerson, withdraw]) action.mockReset();
  dispatch.mockReset();
});

describe("Shadow profile sheet (Screen 8 → Shadow profile; FEAT-009)", () => {
  it("opens from the thread header identity and names the shadow, the owner, and the agent line", () => {
    renderThread();
    const dialog = openProfile(/Mira Chen/);

    expect(within(dialog).getByRole("heading", { name: "Wren" })).toBeInTheDocument();
    expect(within(dialog).getByText("Speaks for")).toBeInTheDocument();
    expect(within(dialog).getByText("Mira Chen")).toBeInTheDocument();
    expect(
      within(dialog).getByText("Wren is an automated agent. It speaks only for Mira Chen."),
    ).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Report" })).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Block Mira Chen" }),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Withdraw consent" }),
    ).toBeInTheDocument();
  });

  it("drops Withdraw consent once consent is none", () => {
    renderThread({ consent: "none" });
    const dialog = openProfile(/Mira Chen/);

    expect(within(dialog).getByRole("button", { name: "Report" })).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Block Mira Chen" }),
    ).toBeInTheDocument();
    expect(within(dialog).queryByRole("button", { name: "Withdraw consent" })).toBeNull();
  });

  it("offers the block variant Unblock, Report, and Withdraw consent", () => {
    renderThread({ block: BLOCK });
    const dialog = openProfile(/Mira Chen/);

    expect(
      within(dialog).getByRole("button", { name: "Unblock Mira Chen" }),
    ).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Report" })).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Withdraw consent" }),
    ).toBeInTheDocument();
    expect(within(dialog).queryByRole("button", { name: "Block Mira Chen" })).toBeNull();
  });

  it("notes that the other person is unavailable and leaves Report and Withdraw consent", () => {
    renderThread({ contactUnavailable: true });
    const dialog = openProfile(/Mira Chen/);

    expect(
      within(dialog).getByText(
        "This person is unavailable right now. You can still report this thread.",
      ),
    ).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Report" })).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Withdraw consent" }),
    ).toBeInTheDocument();
    expect(within(dialog).queryByRole("button", { name: /Block/ })).toBeNull();
  });

  it("offers Report only after the friendship ended and says contact ended", () => {
    renderThread({ friendshipStatus: "revoked" });
    const dialog = openProfile(/Mira Chen/);

    expect(
      within(dialog).getByText(
        "This friendship ended, so there is no contact to manage here. You can still report this thread.",
      ),
    ).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Report" })).toBeInTheDocument();
    expect(within(dialog).queryByRole("button", { name: /Block/ })).toBeNull();
    expect(within(dialog).queryByRole("button", { name: "Unblock Mira Chen" })).toBeNull();
    expect(within(dialog).queryByRole("button", { name: "Withdraw consent" })).toBeNull();
  });

  it("keeps the shadow and owner with the agent line when the contact state fails", () => {
    renderThread({ profileError: true });
    const dialog = openProfile(/Mira Chen/);

    expect(within(dialog).getByRole("heading", { name: "Wren" })).toBeInTheDocument();
    expect(within(dialog).getByText("Mira Chen")).toBeInTheDocument();
    expect(
      within(dialog).getByText("Wren is an automated agent. It speaks only for Mira Chen."),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByText("The contact state for this profile did not load."),
    ).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Try again" })).toBeInTheDocument();
    expect(within(dialog).queryByRole("button", { name: "Report" })).toBeNull();
    expect(within(dialog).queryByRole("button", { name: /Block/ })).toBeNull();
    expect(within(dialog).queryByRole("button", { name: "Withdraw consent" })).toBeNull();
  });

  it("names the owner's own shadow, states who it acts for, and links Voice settings with no actions", () => {
    renderThread({ ownerShadow: true });
    const dialog = openProfile(/Umbra/);

    expect(within(dialog).getByRole("heading", { name: "Umbra" })).toBeInTheDocument();
    expect(within(dialog).getByText("Acts for")).toBeInTheDocument();
    expect(within(dialog).getByText("Dana Whitfield")).toBeInTheDocument();
    expect(
      within(dialog).getByText("Umbra acts for Dana Whitfield. It is an automated agent."),
    ).toBeInTheDocument();
    expect(within(dialog).getByRole("link", { name: "Voice settings" })).toHaveAttribute(
      "href",
      "/settings#voice",
    );
    expect(within(dialog).queryByRole("button", { name: "Report" })).toBeNull();
    expect(within(dialog).queryByRole("button", { name: /Block/ })).toBeNull();
    expect(within(dialog).queryByRole("button", { name: "Withdraw consent" })).toBeNull();
  });
});

describe("Shadow profile actions (Screen 8; FEAT-010)", () => {
  it("files a report from the sheet", async () => {
    report.mockResolvedValue({ ok: true, data: { id: "report-1" } });
    renderThread();
    const sheet = openProfile(/Mira Chen/);

    fireEvent.click(within(sheet).getByRole("button", { name: "Report" }));
    fireEvent.change(screen.getByRole("textbox", { name: "What happened?" }), {
      target: { value: "They kept messaging after I asked them to stop." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send report" }));

    await waitFor(() =>
      expect(report).toHaveBeenCalledWith({
        threadId: "thread-1",
        category: "harassment",
        detail: "They kept messaging after I asked them to stop.",
      }),
    );
  });

  it("blocks and unblocks the other person from the sheet", async () => {
    blockPerson.mockResolvedValue({ ok: true, data: BLOCK });
    unblockPerson.mockResolvedValue({ ok: true, data: null });

    const blocked = renderThread();
    const sheet = openProfile(/Mira Chen/);
    fireEvent.click(within(sheet).getByRole("button", { name: "Block Mira Chen" }));
    fireEvent.click(screen.getByRole("button", { name: "Block" }));

    await waitFor(() =>
      expect(blockPerson).toHaveBeenCalledWith({
        threadId: "thread-1",
        blockedUserId: "them",
      }),
    );
    expect(await screen.findByText("You blocked Mira Chen")).toBeInTheDocument();
    blocked.unmount();

    renderThread({ block: BLOCK });
    const blockedSheet = openProfile(/Mira Chen/);
    fireEvent.click(
      within(blockedSheet).getByRole("button", { name: "Unblock Mira Chen" }),
    );

    await waitFor(() =>
      expect(unblockPerson).toHaveBeenCalledWith({
        threadId: "thread-1",
        blockId: "block-1",
      }),
    );
    expect(
      await screen.findByText("You unblocked Mira Chen. Consent stays off until you grant it again."),
    ).toBeInTheDocument();
  });

  it("withdraws consent from the sheet", async () => {
    withdraw.mockResolvedValue({ ok: true, data: { id: "friendship-1" } });
    renderThread();
    const sheet = openProfile(/Mira Chen/);

    fireEvent.click(within(sheet).getByRole("button", { name: "Withdraw consent" }));
    const confirm = screen.getByRole("dialog", { name: "Withdraw shadow consent" });
    fireEvent.click(within(confirm).getByRole("button", { name: "Withdraw consent" }));

    await waitFor(() =>
      expect(withdraw).toHaveBeenCalledWith({
        threadId: "thread-1",
        friendshipId: "friendship-1",
      }),
    );
    expect(await screen.findByText("Consent withdrawn.")).toBeInTheDocument();
  });
});
