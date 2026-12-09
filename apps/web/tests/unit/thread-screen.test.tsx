import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeAll, describe, expect, it, vi } from "vitest";

import type { components } from "../../lib/api/schema";
import type {
  HeldMessage,
  PauseCause,
  ThreadDetail,
} from "../../app/(owner)/threads/[threadId]/thread-types";

const decide = vi.hoisted(() => vi.fn());
const send = vi.hoisted(() => vi.fn());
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
  sendThreadMessage: send,
  setThreadPaused: vi.fn(),
  takeOverThread: vi.fn(),
  decideThreadApproval: decide,
  submitThreadReport: vi.fn(),
  withdrawThreadConsent: vi.fn(),
  blockThreadPerson: vi.fn(),
  unblockThreadPerson: vi.fn(),
  confirmThreadMemory: vi.fn(),
  saveThreadMemory: vi.fn(),
  dismissThreadMemory: vi.fn(),
}));

import { ThreadScreen } from "../../app/(owner)/threads/[threadId]/thread-screen";
import type {
  MemoryProposalItem,
  MemoryThreadNotice,
} from "../../app/(owner)/threads/[threadId]/thread-memory-model";
import type { Message } from "../../app/(owner)/threads/[threadId]/thread-types";
import type { ProposalView } from "../../app/(owner)/threads/[threadId]/thread-proposals-model";

type ApprovalListItem = components["schemas"]["ApprovalListItem"];

const AT = "2026-12-05T10:00:00.000Z";

interface PauseOptions {
  pauseCauses?: readonly PauseCause[];
  pausedByUserId?: string | null;
  pausedAt?: string | null;
}

function threadDetail(
  status: "active" | "paused" | "closed" = "active",
  pause: PauseOptions = {},
): ThreadDetail {
  return {
    thread: {
      id: "thread-1",
      kind: "shadow_shadow",
      status,
      pauseCauses: [
        ...(pause.pauseCauses ?? (status === "paused" ? ["safety"] : [])),
      ],
      pausedByUserId: pause.pausedByUserId ?? null,
      pausedAt: pause.pausedAt ?? null,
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
    shadows: [
      {
        id: "shadow-1",
        userId: "me",
        name: "Umbra",
        tone: "plain",
        formality: "neutral",
        replyLength: "balanced",
        emojiUse: "sparing",
        status: "active",
        modelVersion: "test-model",
        createdAt: "2026-12-01T10:00:00.000Z",
      },
    ],
  };
}

function ownerShadowDetail(): ThreadDetail {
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
    shadows: [
      {
        id: "shadow-1",
        userId: "me",
        name: "Umbra",
        tone: "plain",
        formality: "neutral",
        replyLength: "balanced",
        emojiUse: "sparing",
        status: "active",
        modelVersion: "test-model",
        createdAt: "2026-12-01T10:00:00.000Z",
      },
    ],
  };
}

function message(overrides: Partial<Message> = {}): Message {
  return {
    id: "m1",
    threadId: "thread-1",
    senderType: "shadow",
    senderShadowId: "shadow-1",
    body: "Saturday at ten works for both of us.",
    disclosureLabel: "Dana Whitfield's shadow",
    status: "delivered",
    createdAt: AT,
    ...overrides,
  };
}

function approval(expiresAt = "2026-12-06T12:00:00.000Z"): ApprovalListItem {
  return {
    approval: {
      id: "ap-1",
      actionId: "action-1",
      ownerUserId: "me",
      status: "pending",
      createdAt: AT,
      expiresAt,
    },
    action: {
      id: "action-1",
      threadId: "thread-1",
      actorShadowId: "shadow-1",
      ownerUserId: "me",
      category: "purchase",
      targetService: "none",
      description: "Reserve the corner table for four.",
      parameters: {
        merchant: "The Corner Table",
        amountCents: 1_200,
        currency: "USD",
      },
      riskLevel: "medium",
      status: "proposed",
      reversible: false,
      costCents: 1_200,
      versions: [
        {
          versionNumber: 1,
          source: "proposed",
          description: "Reserve the corner table for four.",
          parameters: {
            merchant: "The Corner Table",
            amountCents: 1_200,
            currency: "USD",
          },
          costCents: 1_200,
          createdAt: AT,
        },
      ],
      createdAt: AT,
    },
  };
}

function renderScreen(options: {
  messages?: Message[];
  heldMessages?: HeldMessage[];
  approval?: ApprovalListItem | null;
  status?: "active" | "paused" | "closed";
  pause?: PauseOptions;
  consent?: "none" | "one_time" | "persistent";
  initialNow?: string;
  ownerShadow?: boolean;
  friendshipStatus?: "accepted" | "revoked";
  proposals?: readonly MemoryProposalItem[];
  memoryNotice?: MemoryThreadNotice;
  threadProposals?: readonly ProposalView[];
  focusIntent?: boolean;
}) {
  return render(
    <ThreadScreen
      thread={
        options.ownerShadow === true
          ? ownerShadowDetail()
          : threadDetail(options.status, options.pause)
      }
      messages={options.messages ?? [message()]}
      heldMessages={options.heldMessages ?? []}
      approval={options.approval ?? null}
      friendship={
        options.ownerShadow === true
          ? null
          : {
              id: "friendship-1",
              status: options.friendshipStatus ?? "accepted",
              shadowConsent: options.consent ?? "persistent",
            }
      }
      currentUserId="me"
      locale="en-US"
      timeZone="Etc/UTC"
      initialNow={options.initialNow ?? AT}
      proposals={options.proposals ?? []}
      memoryNotice={options.memoryNotice ?? null}
      threadProposals={options.threadProposals ?? []}
      focusIntent={options.focusIntent ?? false}
      messagesError={false}
      approvalsError={false}
      friendshipError={false}
    />,
  );
}

beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function showModal(this: HTMLDialogElement) {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function close(this: HTMLDialogElement) {
    this.removeAttribute("open");
  };
});

describe("ThreadScreen (Screen 8)", () => {
  it("names the friend, states the disclosure, and labels the agent message", () => {
    renderScreen({});

    expect(screen.getByRole("heading", { name: /Mira Chen/ })).toBeInTheDocument();
    expect(screen.getByText("Two shadows are speaking")).toBeInTheDocument();
    expect(
      screen.getByText(/between Dana Whitfield's shadow and Mira Chen's shadow/),
    ).toBeInTheDocument();
    expect(screen.getByText("Saturday at ten works for both of us.")).toBeInTheDocument();
    expect(screen.getAllByText("Agent").length).toBeGreaterThan(0);
    expect(dispatch).toHaveBeenCalledWith("thread_opened", { kind: "shadow_shadow" });
  });

  it("links the thread menu to the action log now the route exists", () => {
    renderScreen({});

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));

    expect(screen.getByRole("menuitem", { name: "Action log" })).toHaveAttribute(
      "href",
      "/activity",
    );
  });

  it("shows the empty prompt and a safety pause without offering Resume", () => {
    renderScreen({
      messages: [],
      status: "paused",
      pause: { pauseCauses: ["safety"] },
    });

    expect(screen.getByRole("heading", { name: "No messages yet" })).toBeInTheDocument();
    expect(screen.getByText("Paused for safety review")).toBeInTheDocument();
    expect(
      screen.getByText("A safety review is checking a message before this thread can continue."),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    expect(screen.queryByRole("menuitem", { name: "Pause thread" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Resume thread" })).toBeNull();
  });

  it("names the pausing owner and when they paused, and leaves the composer usable", () => {
    renderScreen({
      status: "paused",
      pause: {
        pauseCauses: ["owner"],
        pausedByUserId: "them",
        pausedAt: "2026-12-05T10:00:00.000Z",
      },
    });

    expect(screen.getByText("Paused by Mira Chen")).toBeInTheDocument();
    expect(
      screen.getByText(/Mira Chen paused this thread on Dec 5, 2026/),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("textbox", { name: "Write as yourself" }),
    ).toBeEnabled();
  });

  it("offers Resume only to the owner who paused the thread", () => {
    renderScreen({
      status: "paused",
      pause: { pauseCauses: ["owner"], pausedByUserId: "me" },
    });

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    expect(
      screen.getByRole("menuitem", { name: "Resume thread" }),
    ).toBeInTheDocument();
  });

  it("shows the other owner no Resume control", () => {
    renderScreen({
      status: "paused",
      pause: { pauseCauses: ["owner"], pausedByUserId: "them" },
    });

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    expect(screen.queryByRole("menuitem", { name: "Resume thread" })).toBeNull();
  });

  it("separates an owner pause from a safety review and offers no Resume until it clears", () => {
    renderScreen({
      status: "paused",
      pause: {
        pauseCauses: ["owner", "safety"],
        pausedByUserId: "me",
        pausedAt: "2026-12-05T10:00:00.000Z",
      },
    });

    expect(screen.getByText("Paused by Dana Whitfield")).toBeInTheDocument();
    expect(screen.getByText("Paused for safety review")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    expect(screen.queryByRole("menuitem", { name: "Resume thread" })).toBeNull();
  });

  it("explains a provider pause as its own cause", () => {
    renderScreen({ status: "paused", pause: { pauseCauses: ["provider"] } });

    expect(screen.getByText("Replies are on hold")).toBeInTheDocument();
    expect(
      screen.getByText(/The model provider was unavailable/),
    ).toBeInTheDocument();
  });

  it("offers no pause control once consent ended", () => {
    renderScreen({ consent: "none" });

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    expect(screen.queryByRole("menuitem", { name: "Pause thread" })).toBeNull();
  });

  it("offers no pause control on a closed thread", () => {
    renderScreen({ status: "closed" });

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    expect(screen.queryByRole("menuitem", { name: "Pause thread" })).toBeNull();
  });

  it("renders a held self-harm message with its notice and crisis resources", () => {
    renderScreen({
      messages: [message({ status: "held", body: "I have been thinking about hurting myself." })],
      heldMessages: [
        {
          messageId: "m1",
          category: "self_harm",
          reason: "The message describes self-harm intent.",
          status: "held",
        },
      ],
    });

    expect(screen.getByText("This message is held for review")).toBeInTheDocument();
    expect(screen.getByText("Self-harm risk")).toBeInTheDocument();
    expect(screen.getByText("The message describes self-harm intent.")).toBeInTheDocument();
    expect(screen.getByText("If you or someone else is in danger")).toBeInTheDocument();
  });

  it("keeps the decision card inside the message timeline", () => {
    renderScreen({ approval: approval() });

    const timeline = screen.getByRole("region", { name: "Messages" });
    expect(
      within(timeline).getByRole("heading", { name: "A decision needs you" }),
    ).toBeInTheDocument();
  });

  it("opens the approval sheet and approves the proposed action", async () => {
    const item = approval();
    decide.mockResolvedValue({
      ok: true,
      data: { approval: { ...item.approval, status: "approved" }, action: item.action },
    });

    renderScreen({ approval: item });

    expect(screen.getByRole("heading", { name: "A decision needs you" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Review this action" }));
    expect(document.querySelector("dialog[open]")).not.toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Approve" }));

    await waitFor(() =>
      expect(decide).toHaveBeenCalledWith(
        expect.objectContaining({
          threadId: "thread-1",
          approvalId: "ap-1",
          status: "approved",
        }),
      ),
    );
    expect(await screen.findByText("Approved. Your shadow can continue.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View action detail" })).toHaveAttribute(
      "href",
      `/activity/${item.action.id}`,
    );
    expect(screen.getByRole("link", { name: "View action log" })).toHaveAttribute(
      "href",
      "/activity",
    );
    expect(dispatch).toHaveBeenCalledWith("action_approved", {
      category: "purchase",
      riskLevel: "medium",
    });
  });

  it("explains an expired approval and offers a fresh plan", () => {
    renderScreen({
      approval: approval("2020-01-01T00:00:00.000Z"),
      initialNow: "2020-01-02T00:00:00.000Z",
    });

    expect(screen.getByRole("heading", { name: "This request expired" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Ask for a new plan" })).toBeInTheDocument();
  });
});

describe("ThreadScreen ended state (Screen 8 → Ended; FEAT-003)", () => {
  it("shows the ended notice and keeps the thread readable", () => {
    renderScreen({ friendshipStatus: "revoked" });

    expect(screen.getByText("The friendship ended")).toBeInTheDocument();
    expect(
      screen.getByText(/This conversation is read-only now\. The messages stay here/),
    ).toBeInTheDocument();
    expect(screen.getByText("Saturday at ten works for both of us.")).toBeInTheDocument();
    expect(screen.getByText("Closed")).toBeInTheDocument();
  });

  it("drops the composer, approval, and every contact control, and leaves Report", () => {
    renderScreen({ friendshipStatus: "revoked", approval: approval() });

    expect(screen.queryByRole("textbox", { name: "Write as yourself" })).toBeNull();
    expect(screen.queryByRole("heading", { name: "A decision needs you" })).toBeNull();
    expect(screen.queryByText("This thread is paused")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));

    expect(screen.getByRole("menuitem", { name: "Report" })).toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: "Pause thread" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Resume thread" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Take over" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: /Block/ })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Withdraw consent" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Manage consent in Friends" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Action log" })).toBeNull();
  });
});

describe("ThreadScreen owner-shadow state (Screen 8 → Owner shadow; Flow 7)", () => {
  const reply = message({
    id: "m2",
    threadId: "thread-shadow",
    senderType: "shadow",
    senderShadowId: "shadow-1",
    body: "I will keep your mornings free.",
    disclosureLabel: "Umbra",
    createdAt: "2026-12-05T10:01:00.000Z",
  });
  const statement = message({
    id: "m1",
    threadId: "thread-shadow",
    senderType: "human",
    senderUserId: "me",
    body: "I don't take meetings before ten.",
    disclosureLabel: "You",
  });

  it("names the shadow, keeps the disclosure, and sends as the owner", () => {
    renderScreen({
      ownerShadow: true,
      messages: [statement, reply],
    });

    expect(screen.getByRole("heading", { name: /Umbra/ })).toBeInTheDocument();
    expect(screen.getByText("Your shadow is speaking")).toBeInTheDocument();
    expect(
      screen.getByText(/Umbra speaks for you in this conversation/),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("textbox", { name: "What do you want to arrange?" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Send intent" }),
    ).toBeInTheDocument();
  });

  it("shows the proposal card Aster waits on inside the conversation", () => {
    renderScreen({
      ownerShadow: true,
      messages: [statement, reply],
      threadProposals: [
        {
          id: "proposal-1",
          recipientName: "Jonas Meyer",
          consent: "persistent",
          draftBody: "Dana would like dinner this week.",
          policyBlocked: false,
          policyReason: null,
          createdAt: "2026-12-05T10:00:00.000Z",
          confirmed: false,
          cancelled: false,
          spawned: null,
        },
      ],
    });

    expect(
      screen.getByRole("heading", { name: "A conversation with Jonas Meyer" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send" })).toBeInTheDocument();
  });

  it("focuses the intent composer when the route opened from the shadow row", () => {
    renderScreen({ ownerShadow: true, focusIntent: true });

    expect(
      screen.getByRole("textbox", { name: "What do you want to arrange?" }),
    ).toHaveFocus();
  });

  it("hides report, block, consent, takeover, pause, and resume controls", () => {
    renderScreen({ ownerShadow: true, messages: [statement, reply] });

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));

    expect(screen.queryByRole("menuitem", { name: "Report" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: /Block/ })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Withdraw consent" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Take over" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Pause thread" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Resume thread" })).toBeNull();
    expect(screen.getByRole("menuitem", { name: "Action log" })).toBeInTheDocument();
  });

  it("renders the proposal card inside the timeline after the reply", () => {
    renderScreen({
      ownerShadow: true,
      messages: [statement, reply],
      proposals: [
        {
          id: "memory-1",
          kindLabel: "Preference",
          content: "Does not take meetings before ten.",
          sourceLabel: "10:00 AM",
        },
      ],
    });

    const timeline = screen.getByRole("region", { name: "Messages" });
    expect(within(timeline).getByText("A memory to keep")).toBeInTheDocument();
    expect(within(timeline).getByText("Preference")).toBeInTheDocument();
    expect(within(timeline).getByRole("button", { name: "Confirm" })).toBeInTheDocument();
  });

  it("renders the not-saved note and the limited notice", () => {
    renderScreen({
      ownerShadow: true,
      messages: [statement, reply],
      memoryNotice: "not_saved",
    });
    expect(
      screen.getByText(
        "That statement was not saved. Your shadow will keep learning from what you tell it.",
      ),
    ).toBeInTheDocument();

    renderScreen({
      ownerShadow: true,
      messages: [statement, reply],
      memoryNotice: "limited",
    });
    expect(screen.getByText("This reply used your profile only")).toBeInTheDocument();
    expect(
      screen.getByText(/Memory was unavailable when your shadow replied/),
    ).toBeInTheDocument();
  });
});
