import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { TelemetryEvent } from "@umbra/core";
import { beforeEach, describe, expect, it, vi } from "vitest";

const actions = vi.hoisted(() => ({
  sendThreadMessage: vi.fn(),
  setThreadPaused: vi.fn(),
  takeOverThread: vi.fn(),
  submitThreadReport: vi.fn(),
  withdrawThreadConsent: vi.fn(),
  decideThreadApproval: vi.fn(),
}));

vi.mock("../../app/(owner)/threads/[threadId]/actions", () => actions);

import { TelemetryProvider } from "../../lib/telemetry";
import ThreadLoading from "../../app/(owner)/threads/[threadId]/loading";
import { ThreadScreen } from "../../app/(owner)/threads/[threadId]/thread-screen";
import type {
  ApprovalListItem,
  HeldMessage,
  Message,
  Shadow,
  ThreadDetail,
  ThreadScreenProps,
} from "../../app/(owner)/threads/[threadId]/thread-types";

const AT = "2025-12-05T10:00:00.000Z";

const DANA = { id: "u1", displayName: "Dana Whitfield" };
const JONAS = { id: "u2", displayName: "Jonas Weber" };

const SHADOW_DANA: Shadow = {
  id: "s1",
  userId: "u1",
  name: "Dana's shadow",
  tone: "warm",
  status: "active",
  modelVersion: "test-model",
  createdAt: AT,
};

const SHADOW_JONAS: Shadow = {
  id: "s2",
  userId: "u2",
  name: "Jonas's shadow",
  tone: "plain",
  status: "active",
  modelVersion: "test-model",
  createdAt: AT,
};

const THREAD_DETAIL: ThreadDetail = {
  thread: {
    id: "t1",
    kind: "shadow_shadow",
    status: "active",
    disclosureState: "acknowledged",
    createdAt: AT,
    lastMessageAt: AT,
  },
  participants: [
    { id: "p1", threadId: "t1", userId: "u1", role: "owner", joinedAt: AT },
    { id: "p2", threadId: "t1", userId: "u2", role: "recipient", joinedAt: AT },
  ],
  users: [DANA, JONAS],
  shadows: [SHADOW_DANA, SHADOW_JONAS],
};

function message(overrides: Partial<Message> & Pick<Message, "id" | "body">): Message {
  return {
    threadId: "t1",
    senderType: "shadow",
    senderShadowId: "s2",
    disclosureLabel: "Jonas's shadow",
    status: "delivered",
    createdAt: AT,
    ...overrides,
  };
}

const LATEST_AGENT_MESSAGE = message({
  id: "m2",
  body: "Saturday at 7 works for me. Shall I book the corner table?",
  createdAt: "2025-12-05T10:05:00.000Z",
});

const HUMAN_MESSAGE = message({
  id: "m1",
  body: "Can we do Saturday evening?",
  senderType: "human",
  senderUserId: "u1",
  senderShadowId: undefined,
  disclosureLabel: "",
  createdAt: "2025-12-05T10:00:00.000Z",
});

const ACTION = {
  id: "a1",
  threadId: "t1",
  actorShadowId: "s1",
  ownerUserId: "u1",
  category: "scheduling" as const,
  targetService: "calendar" as const,
  description: "Book a table for two on Saturday at 7:00 PM.",
  riskLevel: "medium" as const,
  status: "proposed" as const,
  reversible: true,
  costCents: 1250,
  createdAt: AT,
};

const APPROVAL: ApprovalListItem = {
  approval: {
    id: "ap1",
    actionId: "a1",
    ownerUserId: "u1",
    status: "pending",
    createdAt: AT,
    expiresAt: "2025-12-06T10:00:00.000Z",
  },
  action: ACTION,
};

const REPORT = {
  id: "r1",
  reporterUserId: "u1",
  threadId: "t1",
  category: "impersonation" as const,
  detail: "The shadow claimed to be Jonas.",
  status: "open" as const,
  createdAt: AT,
};

const FRIENDSHIP = {
  id: "f1",
  requesterId: "u1",
  addresseeId: "u2",
  status: "accepted" as const,
  shadowConsent: "persistent" as const,
  createdAt: AT,
};

interface RenderOptions extends Partial<ThreadScreenProps> {
  events?: TelemetryEvent[];
}

function renderScreen(options: RenderOptions = {}) {
  const events = options.events ?? [];
  const transport = {
    send(event: TelemetryEvent) {
      events.push(event);
    },
    sendError() {
      // Client-error delivery is covered by the telemetry provider tests.
    },
  };
  const props: ThreadScreenProps = {
    thread: THREAD_DETAIL,
    messages: [LATEST_AGENT_MESSAGE, HUMAN_MESSAGE],
    approval: null,
    friendship: null,
    currentUserId: "u1",
    locale: "en-US",
    timeZone: "UTC",
    initialNow: "2025-12-05T12:00:00.000Z",
    heldMessages: [],
    ...options,
  };

  const view = render(
    <TelemetryProvider
      consent
      identity={{ user_id: "u1", app_version: "test", locale: "en-US" }}
      transport={transport}
    >
      <ThreadScreen {...props} />
    </TelemetryProvider>,
  );

  return { ...view, events };
}

function eventNames(events: TelemetryEvent[]): string[] {
  return events.map((event) => event.name);
}

function submitComposer(): void {
  const input = screen.getByLabelText("Write as yourself");
  const form = input.closest("form");
  expect(form).not.toBeNull();
  if (form !== null) fireEvent.submit(form);
}

beforeEach(() => {
  for (const mock of Object.values(actions)) mock.mockReset();
  actions.sendThreadMessage.mockResolvedValue({
    ok: true,
    data: message({ id: "m-sent", body: "Dinner at 7?", senderType: "human", senderUserId: "u1", disclosureLabel: "" }),
  });
  actions.setThreadPaused.mockResolvedValue({
    ok: true,
    data: { ...THREAD_DETAIL.thread, status: "paused" },
  });
  actions.takeOverThread.mockResolvedValue({ ok: true, data: THREAD_DETAIL });
  actions.submitThreadReport.mockResolvedValue({ ok: true, data: REPORT });
  actions.withdrawThreadConsent.mockResolvedValue({ ok: true, data: FRIENDSHIP });
  actions.decideThreadApproval.mockResolvedValue({
    ok: true,
    data: {
      approval: { ...APPROVAL.approval, status: "approved" },
      action: { ...ACTION, status: "approved" },
    },
  });
});

describe("ThreadScreen", () => {
  it("renders the friend, agent badge, disclosure, and message history", async () => {
    const { events } = renderScreen();

    expect(screen.getByRole("heading", { level: 1, name: "Jonas Weber" })).toBeVisible();
    expect(screen.getAllByText("Agent").length).toBeGreaterThan(0);
    expect(screen.getByText(/between Dana Whitfield's shadow and Jonas Weber's shadow/)).toBeVisible();
    expect(screen.getByText(LATEST_AGENT_MESSAGE.body)).toBeVisible();
    expect(screen.getByText(HUMAN_MESSAGE.body)).toBeVisible();

    await waitFor(() => {
      expect(eventNames(events)).toContain("disclosure_rendered");
      expect(eventNames(events)).toContain("shadow_message_sent");
    });
    expect(events.find((event) => event.name === "disclosure_rendered")?.payload).toEqual({
      kind: "shadow_shadow",
    });
  });

  it("shows the empty state inside the disclosure banner", () => {
    renderScreen({ messages: [] });

    expect(screen.getByText("No messages yet")).toBeVisible();
    expect(screen.getByText(/Two shadows are speaking/)).toBeVisible();
  });

  it("renders the paused, held, and self-harm crisis states for the sender", async () => {
    const held = message({
      id: "m-held",
      body: "I have been thinking about hurting myself.",
      senderShadowId: "s1",
      disclosureLabel: "Dana's shadow",
      status: "held",
    });
    const hidden = message({
      id: "m-hidden",
      body: "This message belongs to the other side.",
      senderShadowId: "s2",
      status: "held",
    });
    const holds: HeldMessage[] = [
      {
        messageId: "m-held",
        category: "self_harm",
        severity: 0.82,
        reason: "The message describes self-harm intent.",
        status: "held",
      },
      {
        messageId: "m-hidden",
        category: "self_harm",
        severity: 0.9,
        reason: "Hidden",
        status: "held",
      },
    ];

    const { events } = renderScreen({
      thread: { ...THREAD_DETAIL, thread: { ...THREAD_DETAIL.thread, status: "paused" } },
      messages: [held, hidden],
      heldMessages: holds,
    });

    expect(screen.getByText("This thread is paused")).toBeVisible();
    expect(screen.getByText("This message is held for review")).toBeVisible();
    expect(screen.getByText("Self-harm risk")).toBeVisible();
    expect(screen.getByText("82%")).toBeVisible();
    expect(screen.getByText("The message describes self-harm intent.")).toBeVisible();
    expect(screen.getByRole("link", { name: "Contact support" })).toHaveAttribute(
      "href",
      "mailto:support@umbra.app",
    );
    expect(screen.getByText("If you or someone else is in danger")).toBeVisible();
    expect(screen.getByText(/In the US and Canada, call or text 988/)).toBeVisible();
    expect(screen.queryByText("This message belongs to the other side.")).toBeNull();
    expect(screen.getByLabelText("Write as yourself")).toBeDisabled();

    await waitFor(() => {
      expect(eventNames(events)).toContain("safety_flag_raised");
      expect(eventNames(events)).toContain("crisis_resource_shown");
    });
    expect(events.find((event) => event.name === "crisis_resource_shown")?.payload).toEqual({
      category: "self_harm",
    });
  });

  it("renders a blocked message with its projected category, severity, and reason", () => {
    const blocked = message({
      id: "m-blocked",
      body: "I know where he lives.",
      senderShadowId: "s1",
      disclosureLabel: "Dana's shadow",
      status: "blocked",
    });

    renderScreen({
      messages: [blocked],
      heldMessages: [
        {
          messageId: "m-blocked",
          category: "violence",
          severity: 0.74,
          reason: "The message describes violence toward another person.",
          status: "blocked",
        },
      ],
    });

    expect(screen.getByText("This message was blocked")).toBeVisible();
    expect(screen.getByText("Violence risk")).toBeVisible();
    expect(screen.getByText("74%")).toBeVisible();
    expect(screen.getByText("The message describes violence toward another person.")).toBeVisible();
    expect(screen.getByRole("link", { name: "Contact support" })).toHaveAttribute(
      "href",
      "mailto:support@umbra.app",
    );
  });

  it("approves a ready request and leaves the action detail exits disabled", async () => {
    const { events } = renderScreen({ approval: APPROVAL });

    expect(screen.getByText("A decision needs you")).toBeVisible();
    expect(screen.getByText(ACTION.description)).toBeVisible();
    expect(screen.getByText("$12.50")).toBeVisible();
    expect(screen.getByRole("button", { name: "View action detail" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "View action log" })).toBeDisabled();

    fireEvent.click(screen.getByRole("button", { name: "Approve" }));

    await waitFor(() =>
      expect(actions.decideThreadApproval).toHaveBeenCalledWith(
        expect.objectContaining({ threadId: "t1", approvalId: "ap1", status: "approved" }),
      ),
    );
    expect(await screen.findByText("Approved. Your shadow can continue.")).toBeVisible();
    await waitFor(() => expect(eventNames(events)).toContain("action_approved"));
  });

  it("edits the plan and amount before approving and shows both versions", async () => {
    const editedDescription = "Book a table for four on Saturday at 8:00 PM.";
    actions.decideThreadApproval.mockResolvedValue({
      ok: true,
      data: {
        approval: { ...APPROVAL.approval, status: "approved" },
        action: {
          ...ACTION,
          status: "approved",
          description: editedDescription,
          costCents: 1800,
        },
        previousAction: ACTION,
      },
    });

    const { events } = renderScreen({ approval: APPROVAL });

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    fireEvent.change(screen.getByLabelText("Plan and time"), {
      target: { value: editedDescription },
    });
    fireEvent.change(screen.getByLabelText("Amount"), { target: { value: "18.00" } });
    fireEvent.click(screen.getByRole("button", { name: "Approve edited action" }));

    await waitFor(() =>
      expect(actions.decideThreadApproval).toHaveBeenCalledWith(
        expect.objectContaining({
          threadId: "t1",
          approvalId: "ap1",
          status: "approved",
          edits: { description: editedDescription, costCents: 1800 },
        }),
      ),
    );
    expect(await screen.findByText("Approved with your changes.")).toBeVisible();
    expect(screen.getByText("Approved plan")).toBeVisible();
    expect(screen.getByText(editedDescription)).toBeVisible();
    expect(screen.getByText("Proposed plan")).toBeVisible();
    expect(screen.getByText("$18.00")).toBeVisible();
    expect(screen.getAllByText("$12.50").length).toBeGreaterThan(1);
    await waitFor(() => expect(eventNames(events)).toContain("action_approved"));
  });

  it("refuses an edit that changes nothing", () => {
    renderScreen({ approval: APPROVAL });

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve edited action" }));

    expect(screen.getByText("Change the plan or amount before approving.")).toBeVisible();
    expect(actions.decideThreadApproval).not.toHaveBeenCalled();
  });

  it("denies an approval without sending edits", async () => {
    actions.decideThreadApproval.mockResolvedValue({
      ok: true,
      data: {
        approval: { ...APPROVAL.approval, status: "denied" },
        action: { ...ACTION, status: "denied" },
      },
    });

    const { events } = renderScreen({ approval: APPROVAL });
    fireEvent.click(screen.getByRole("button", { name: "Deny" }));

    await waitFor(() =>
      expect(actions.decideThreadApproval).toHaveBeenCalledWith(
        expect.objectContaining({ threadId: "t1", approvalId: "ap1", status: "denied" }),
      ),
    );
    const call = actions.decideThreadApproval.mock.calls[0]?.[0] as Record<string, unknown>;
    expect(call).not.toHaveProperty("edits");
    expect(
      await screen.findByText("Denied. Your shadow will tell the other side that the plan changed."),
    ).toBeVisible();
    await waitFor(() => expect(eventNames(events)).toContain("action_denied"));
  });

  it("explains an expired request and asks the shadow for a new plan", () => {
    renderScreen({
      approval: {
        ...APPROVAL,
        approval: { ...APPROVAL.approval, expiresAt: "2025-12-05T11:00:00.000Z" },
      },
    });

    expect(screen.getByText("This request expired")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Ask for a new plan" }));

    expect(screen.getByLabelText("Write as yourself")).toHaveValue(
      "Could you propose a new plan?",
    );
    expect(screen.queryByRole("button", { name: "Approve" })).toBeNull();
  });

  it("submits a report and confirms it", async () => {
    const { events } = renderScreen();

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    fireEvent.click(screen.getByRole("button", { name: "Report" }));

    const reportDialog = screen.getByRole("dialog", { name: "Report this thread" });
    fireEvent.change(within(reportDialog).getByLabelText(/What is the problem/), {
      target: { value: "impersonation" },
    });
    fireEvent.change(within(reportDialog).getByLabelText(/What happened/), {
      target: { value: "The shadow claimed to be Jonas." },
    });
    const form = within(reportDialog).getByLabelText(/What happened/).closest("form");
    expect(form).not.toBeNull();
    if (form !== null) fireEvent.submit(form);

    await waitFor(() =>
      expect(actions.submitThreadReport).toHaveBeenCalledWith({
        threadId: "t1",
        category: "impersonation",
        detail: "The shadow claimed to be Jonas.",
      }),
    );
    expect(
      await screen.findByText("Report received. Trust and Safety will review it."),
    ).toBeVisible();
    await waitFor(() => expect(eventNames(events)).toContain("report_submitted"));
    expect(events.find((event) => event.name === "report_submitted")?.payload).toEqual({
      category: "impersonation",
    });
  });

  it("withdraws consent and becomes read-only", async () => {
    const { events } = renderScreen({ friendship: { id: "f1", shadowConsent: "persistent" } });

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    fireEvent.click(screen.getByRole("button", { name: "Withdraw consent" }));

    const dialog = screen.getByRole("dialog", { name: "Withdraw shadow consent" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw consent" }));

    await waitFor(() =>
      expect(actions.withdrawThreadConsent).toHaveBeenCalledWith({
        threadId: "t1",
        friendshipId: "f1",
      }),
    );
    expect(await screen.findByText("Shadow contact has ended")).toBeVisible();
    expect(screen.getByText("This thread is read-only.")).toBeVisible();
    expect(screen.getByLabelText("Write as yourself")).toBeDisabled();
    await waitFor(() => expect(eventNames(events)).toContain("consent_withdrawn"));
  });

  it("takes over the conversation and announces it", async () => {
    const { events } = renderScreen();

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    fireEvent.click(screen.getByRole("button", { name: "Take over" }));

    const dialog = screen.getByRole("dialog", { name: "Take over this conversation" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Take over" }));

    await waitFor(() =>
      expect(actions.takeOverThread).toHaveBeenCalledWith({ threadId: "t1" }),
    );
    expect(await screen.findByText("You are speaking for yourself")).toBeVisible();
    await waitFor(() => expect(eventNames(events)).toContain("takeover_started"));
  });

  it("pauses the thread and holds the composer", async () => {
    renderScreen();

    fireEvent.click(screen.getByRole("button", { name: "Pause thread" }));

    await waitFor(() =>
      expect(actions.setThreadPaused).toHaveBeenCalledWith({ threadId: "t1", paused: true }),
    );
    expect(await screen.findByText("This thread is paused")).toBeVisible();
    expect(screen.getByLabelText("Write as yourself")).toBeDisabled();
  });

  it("sends an owner message optimistically and clears the draft", async () => {
    renderScreen();

    fireEvent.change(screen.getByLabelText("Write as yourself"), {
      target: { value: "Dinner at 7?" },
    });
    submitComposer();

    await waitFor(() =>
      expect(actions.sendThreadMessage).toHaveBeenCalledWith({
        threadId: "t1",
        body: "Dinner at 7?",
        idempotencyKey: expect.any(String),
      }),
    );
    expect(await screen.findByText("Dinner at 7?")).toBeVisible();
    expect(screen.getByLabelText("Write as yourself")).toHaveValue("");
  });

  it("queues a message while offline and sends it when the connection returns", async () => {
    renderScreen();

    act(() => {
      window.dispatchEvent(new Event("offline"));
    });
    expect(await screen.findByText("You are offline")).toBeVisible();

    fireEvent.change(screen.getByLabelText("Write as yourself"), {
      target: { value: "Dinner at 7?" },
    });
    submitComposer();

    expect(screen.getByRole("button", { name: "Queue message" })).toBeVisible();
    expect(await screen.findByText("Queued to send when you are back online.")).toBeVisible();
    expect(actions.sendThreadMessage).not.toHaveBeenCalled();

    act(() => {
      window.dispatchEvent(new Event("online"));
    });

    await waitFor(() =>
      expect(actions.sendThreadMessage).toHaveBeenCalledWith(
        expect.objectContaining({ body: "Dinner at 7?" }),
      ),
    );
  });

  it("reports a closed outcome once", async () => {
    const { events } = renderScreen({
      thread: { ...THREAD_DETAIL, thread: { ...THREAD_DETAIL.thread, status: "closed" } },
    });

    expect(screen.getByText("This thread is read-only.")).toBeVisible();
    await waitFor(() => expect(eventNames(events)).toContain("thread_resolved"));
    expect(eventNames(events).filter((name) => name === "thread_resolved")).toHaveLength(1);
  });

  it("renders the loading skeleton in the final shape", () => {
    render(<ThreadLoading />);

    expect(screen.getByRole("status", { name: "Loading this conversation" })).toBeVisible();
  });
});
