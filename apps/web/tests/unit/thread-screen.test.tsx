import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeAll, describe, expect, it, vi } from "vitest";

import type { components } from "../../lib/api/schema";
import type { HeldMessage } from "../../app/(owner)/threads/[threadId]/thread-types";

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
}));

import { ThreadScreen } from "../../app/(owner)/threads/[threadId]/thread-screen";
import type { Message } from "../../app/(owner)/threads/[threadId]/thread-types";

type ThreadDetail = components["schemas"]["ThreadDetail"];
type ApprovalListItem = components["schemas"]["ApprovalListItem"];

const AT = "2026-12-05T10:00:00.000Z";

function threadDetail(
  status: "active" | "paused" | "closed" = "active",
): ThreadDetail {
  return {
    thread: {
      id: "thread-1",
      kind: "shadow_shadow",
      status,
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
  initialNow?: string;
}) {
  return render(
    <ThreadScreen
      thread={threadDetail(options.status)}
      messages={options.messages ?? [message()]}
      heldMessages={options.heldMessages ?? []}
      approval={options.approval ?? null}
      friendship={{ id: "friendship-1", shadowConsent: "persistent" }}
      currentUserId="me"
      locale="en-US"
      timeZone="Etc/UTC"
      initialNow={options.initialNow ?? AT}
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

    expect(screen.getByRole("heading", { name: "Mira Chen" })).toBeInTheDocument();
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

  it("shows the empty prompt and the paused notice", () => {
    renderScreen({ messages: [], status: "paused" });

    expect(screen.getByRole("heading", { name: "No messages yet" })).toBeInTheDocument();
    expect(screen.getByText("This thread is paused")).toBeInTheDocument();
    expect(screen.getByText("Messages are on hold while this thread is paused.")).toBeInTheDocument();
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
