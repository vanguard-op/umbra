import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

import type { components } from "../../../lib/api/schema";
import type {
  Block,
  Message,
  Report,
} from "../../../app/(owner)/threads/[threadId]/thread-types";

const actions = vi.hoisted(() => ({
  sendThreadMessage: vi.fn(),
  setThreadPaused: vi.fn(),
  takeOverThread: vi.fn(),
  decideThreadApproval: vi.fn(),
  submitThreadReport: vi.fn(),
  withdrawThreadConsent: vi.fn(),
  blockThreadPerson: vi.fn(),
  unblockThreadPerson: vi.fn(),
}));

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

vi.mock("../../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch,
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

vi.mock("../../../app/(owner)/threads/[threadId]/actions", () => actions);

import { ThreadScreen } from "../../../app/(owner)/threads/[threadId]/thread-screen";

type ThreadDetail = components["schemas"]["ThreadDetail"];
type ApprovalListItem = components["schemas"]["ApprovalListItem"];

const AT = "2026-12-05T10:00:00.000Z";

function threadDetail(): ThreadDetail {
  return {
    thread: {
      id: "thread-1",
      kind: "shadow_shadow",
      status: "active",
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

const MESSAGE: Message = {
  id: "m1",
  threadId: "thread-1",
  senderType: "shadow",
  senderShadowId: "shadow-1",
  body: "Saturday at ten works for both of us.",
  disclosureLabel: "Dana Whitfield's shadow",
  status: "delivered",
  createdAt: AT,
};

const APPROVAL: ApprovalListItem = {
  approval: {
    id: "ap-1",
    actionId: "action-1",
    ownerUserId: "me",
    status: "pending",
    createdAt: AT,
    expiresAt: "2026-12-06T12:00:00.000Z",
  },
  action: {
    id: "action-1",
    threadId: "thread-1",
    actorShadowId: "shadow-1",
    ownerUserId: "me",
    category: "scheduling",
    targetService: "calendar",
    description: "Reserve the corner table for four.",
    parameters: {
      title: "Dinner at the Corner Table",
      startsAt: AT,
      endsAt: "2026-12-06T12:00:00.000Z",
      participants: ["ravi@example.com"],
      location: "The Corner Table",
    },
    riskLevel: "medium",
    status: "proposed",
    reversible: false,
    costCents: 0,
    versions: [
      {
        versionNumber: 1,
        source: "proposed",
        description: "Reserve the corner table for four.",
        parameters: {
          title: "Dinner at the Corner Table",
          startsAt: AT,
          endsAt: "2026-12-06T12:00:00.000Z",
          participants: ["ravi@example.com"],
          location: "The Corner Table",
        },
        costCents: 0,
        createdAt: AT,
      },
    ],
    createdAt: AT,
  },
};

function report(overrides: Partial<Report> = {}): Report {
  return {
    id: "report-1",
    reporterUserId: "me",
    reporterRef: "ref-1",
    source: "user",
    threadId: "thread-1",
    category: "harassment",
    detail: "They kept messaging after I asked them to stop.",
    status: "open",
    createdAt: AT,
    ...overrides,
  };
}

const BLOCK: Block = {
  id: "block-1",
  userId: "me",
  blockedUserId: "them",
  createdAt: "2026-12-03T09:00:00.000Z",
};

interface RenderOptions {
  report?: Report | null;
  reportsError?: boolean;
  block?: Block | null;
  contactUnavailable?: boolean;
  approval?: ApprovalListItem | null;
  consent?: "none" | "one_time" | "persistent";
}

function renderThread(options: RenderOptions = {}) {
  return render(
    <ThreadScreen
      thread={threadDetail()}
      messages={[MESSAGE]}
      heldMessages={[]}
      approval={options.approval ?? null}
      friendship={{ id: "friendship-1", shadowConsent: options.consent ?? "persistent" }}
      report={options.report ?? null}
      reportsError={options.reportsError ?? false}
      block={options.block ?? null}
      contactUnavailable={options.contactUnavailable ?? false}
      currentUserId="me"
      locale="en-US"
      timeZone="Etc/UTC"
      initialNow={AT}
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

beforeEach(() => {
  for (const action of Object.values(actions)) action.mockReset();
  dispatch.mockReset();
});

describe("Thread recipient controls (Screen 8, FEAT-010)", () => {
  it("shows the submitted report notice with its category, filed time, and Settings link", () => {
    renderThread({ report: report() });

    expect(screen.getByText("Report received")).toBeInTheDocument();
    expect(
      screen.getByText("We received your report and will review it."),
    ).toBeInTheDocument();
    expect(screen.getAllByText("Harassment").length).toBeGreaterThan(0);
    expect(screen.getByText("Filed")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "See reports in Settings" })).toHaveAttribute(
      "href",
      "/settings#reports",
    );
  });

  it("shows a triaged case as under review", () => {
    renderThread({ report: report({ status: "triaged" }) });

    expect(screen.getByText("A reviewer is looking into this")).toBeInTheDocument();
    expect(screen.getByText("A reviewer is looking into your report.")).toBeInTheDocument();
  });

  it("shows a resolved case with its outcome and resolution date", () => {
    renderThread({
      report: report({
        status: "resolved",
        resolvedAt: "2026-12-06T08:30:00.000Z",
      }),
    });

    expect(screen.getByText("Report resolved")).toBeInTheDocument();
    expect(screen.getByText("We reviewed your report and took action.")).toBeInTheDocument();
    expect(screen.getByText("Resolved")).toBeInTheDocument();
  });

  it("shows a dismissed case without review detail", () => {
    renderThread({
      report: report({
        status: "dismissed",
        resolvedAt: "2026-12-06T08:30:00.000Z",
      }),
    });

    expect(screen.getByText("Report closed")).toBeInTheDocument();
    expect(
      screen.getByText("We reviewed your report and found no violation."),
    ).toBeInTheDocument();
  });

  it("keeps the conversation usable when the report status fails to load", () => {
    renderThread({ reportsError: true });

    expect(screen.getByText("Your report status could not load.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
    expect(
      screen.getByRole("textbox", { name: "Write as yourself" }),
    ).toBeInTheDocument();
  });

  it("turns the thread read-only when the viewer blocked the other person", () => {
    renderThread({ block: BLOCK, approval: APPROVAL, consent: "none" });

    expect(screen.getByText("You blocked Mira Chen")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Unblock" })).toBeInTheDocument();
    expect(screen.queryByLabelText("Write as yourself")).not.toBeInTheDocument();
    expect(screen.queryByText("A decision needs you")).not.toBeInTheDocument();
    expect(screen.queryByText("Shadow contact has ended")).not.toBeInTheDocument();
  });

  it("shows the other person's block as unavailable without a block label", () => {
    renderThread({ contactUnavailable: true, consent: "none" });

    expect(screen.getByText("This contact is unavailable")).toBeInTheDocument();
    expect(screen.getByText("You can't reach this person right now. This thread is read-only."))
      .toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Unblock" })).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Write as yourself")).not.toBeInTheDocument();
  });

  it("unblocks from the notice and reports a failed unblock inline", async () => {
    actions.unblockThreadPerson.mockResolvedValue({
      ok: false,
      failure: { code: "network", status: 0 },
    });

    renderThread({ block: BLOCK });

    fireEvent.click(screen.getByRole("button", { name: "Unblock" }));

    await waitFor(() =>
      expect(actions.unblockThreadPerson).toHaveBeenCalledWith({
        threadId: "thread-1",
        blockId: "block-1",
      }),
    );
    expect(
      await screen.findByText("The connection dropped. Your action was not sent."),
    ).toBeInTheDocument();
    expect(screen.getByText("You blocked Mira Chen")).toBeInTheDocument();
  });

  it("confirms a block and keeps the dialog open when the write fails", async () => {
    actions.blockThreadPerson.mockResolvedValue({
      ok: false,
      failure: { code: "conflict", status: 409 },
    });

    renderThread({});

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Block Mira Chen" }));

    expect(
      screen.getByRole("heading", { name: "Block Mira Chen?" }),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Block" }));

    await waitFor(() =>
      expect(actions.blockThreadPerson).toHaveBeenCalledWith({
        threadId: "thread-1",
        blockedUserId: "them",
      }),
    );
    await waitFor(() =>
      expect(
        screen.getAllByText(
          "The thread changed before your action arrived. Reload to see the latest state.",
        ).length,
      ).toBeGreaterThan(0),
    );
    expect(document.querySelector("dialog[open]")).not.toBeNull();
  });

  it("hides pause, takeover, and withdraw controls once blocked", () => {
    renderThread({ block: BLOCK });

    fireEvent.click(screen.getByRole("button", { name: "Thread options" }));

    expect(screen.queryByRole("menuitem", { name: "Pause thread" })).not.toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: "Take over" })).not.toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: "Withdraw consent" })).not.toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Unblock Mira Chen" })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Report" })).toBeInTheDocument();
  });
});
