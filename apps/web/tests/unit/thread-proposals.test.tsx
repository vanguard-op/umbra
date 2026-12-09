import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

const sendProposal = vi.hoisted(() => vi.fn());
const cancelProposal = vi.hoisted(() => vi.fn());
const saveDraft = vi.hoisted(() => vi.fn());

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

vi.mock("../../app/(owner)/threads/[threadId]/actions", () => ({
  sendThreadProposal: sendProposal,
  cancelThreadProposal: cancelProposal,
  saveThreadProposalDraft: saveDraft,
}));

import {
  ThreadProposals,
  type ThreadProposalsProps,
} from "../../app/(owner)/threads/[threadId]/thread-proposals";
import type {
  ProposalView,
  SpawnedApprovalView,
} from "../../app/(owner)/threads/[threadId]/thread-proposals-model";
import { stubDialogs } from "./dialog-polyfill";

const NOW = "2026-12-05T12:00:00.000Z";

function proposal(overrides: Partial<ProposalView> = {}): ProposalView {
  return {
    id: "proposal-1",
    recipientName: "Jonas Meyer",
    consent: "persistent",
    draftBody: "Dana would like dinner this week. Are you free Thursday?",
    policyBlocked: false,
    policyReason: null,
    createdAt: "2026-12-05T10:00:00.000Z",
    confirmed: false,
    cancelled: false,
    spawned: null,
    ...overrides,
  };
}

function approval(overrides: Partial<SpawnedApprovalView> = {}): SpawnedApprovalView {
  return {
    proposalId: "proposal-1",
    threadId: "thread-spawned",
    friendName: "Jonas Meyer",
    approval: {
      id: "approval-1",
      status: "pending",
      expiresAt: "2026-12-06T12:00:00.000Z",
    },
    action: {
      description: "Reserve a table for two at The Corner Table.",
      category: "purchase",
      costCents: 1_200,
      riskLevel: "medium",
    },
    ...overrides,
  };
}

function renderHub(overrides: Partial<ThreadProposalsProps> = {}) {
  return render(
    <ThreadProposals
      threadId="thread-shadow"
      items={[proposal()]}
      approvals={[]}
      approvalsError={false}
      shadowName="Aster"
      locale="en-US"
      timeZone="Etc/UTC"
      initialNow={NOW}
      {...overrides}
    />,
  );
}

beforeAll(() => {
  stubDialogs();
});

beforeEach(() => {
  sendProposal.mockReset();
  cancelProposal.mockReset();
  saveDraft.mockReset();
});

describe("Thread proposal card (Screen 8 → Thread proposal card; Flow 12)", () => {
  it("names the friend, the consent state, the draft, and the three decisions", () => {
    renderHub();

    expect(
      screen.getByRole("heading", { name: "A conversation with Jonas Meyer" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Ongoing consent")).toBeInTheDocument();
    expect(
      screen.getAllByText("Dana would like dinner this week. Are you free Thursday?").length,
    ).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Send" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Cancel" })).toBeInTheDocument();
  });

  it("disables Send with the notice when the friend's consent is none", () => {
    renderHub({ items: [proposal({ consent: "none" })] });

    expect(screen.getByText("Contact is not permitted")).toBeInTheDocument();
    expect(
      screen.getByText(/Jonas Meyer has not agreed to shadow contact/),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Cancel" })).toBeInTheDocument();
  });

  it("offers only Cancel when policy blocks the contact", () => {
    renderHub({
      items: [
        proposal({
          policyBlocked: true,
          policyReason: "A messaging rule blocks contact with Jonas Meyer.",
        }),
      ],
    });

    expect(
      screen.getByText("A messaging rule blocks contact with Jonas Meyer."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Send" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
    expect(screen.getByRole("button", { name: "Cancel" })).toBeInTheDocument();
  });

  it("shows progress while sending and becomes the spawned thread card", async () => {
    let resolve: (value: unknown) => void = () => undefined;
    sendProposal.mockReturnValue(
      new Promise((done) => {
        resolve = done;
      }),
    );
    renderHub();

    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(screen.getByRole("button", { name: "Sending" })).toBeDisabled();

    resolve({
      ok: true,
      data: {
        proposal: { id: "proposal-1", status: "confirmed", threadId: "thread-spawned" },
        thread: {
          id: "thread-spawned",
          status: "active",
          lastMessageAt: "2026-12-05T11:00:00.000Z",
          pauseCauses: [],
        },
        message: {},
      },
    });

    expect(
      await screen.findByRole("heading", { name: "With Jonas Meyer" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Open conversation" }),
    ).toHaveAttribute("href", "/threads/thread-spawned");
    expect(
      screen.getByText("Sent. The conversation with Jonas Meyer is open."),
    ).toBeInTheDocument();
    expect(sendProposal).toHaveBeenCalledWith({
      threadId: "thread-shadow",
      proposalId: "proposal-1",
    });
  });

  it("keeps the proposal and reports an inline retry when the send fails", async () => {
    sendProposal.mockResolvedValue({
      ok: false,
      failure: { code: "conflict", status: 409 },
    });
    renderHub();

    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText("The proposal could not be sent.")).toBeInTheDocument();
    expect(
      screen.getAllByText("Dana would like dinner this week. Are you free Thursday?").length,
    ).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("cancels without opening a thread and states that nothing was sent", async () => {
    cancelProposal.mockResolvedValue({
      ok: true,
      data: { id: "proposal-1", status: "cancelled" },
    });
    renderHub();

    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

    expect(await screen.findByText("Nothing was sent.")).toBeInTheDocument();
    await waitFor(() => {
      expect(
        screen.queryByRole("heading", { name: "A conversation with Jonas Meyer" }),
      ).toBeNull();
    });
    expect(cancelProposal).toHaveBeenCalledWith({
      threadId: "thread-shadow",
      proposalId: "proposal-1",
    });
  });

  it("reports nothing was sent for a cancelled proposal without rendering its card", () => {
    renderHub({ items: [proposal({ cancelled: true })] });

    expect(screen.getByText("Nothing was sent.")).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "A conversation with Jonas Meyer" }),
    ).toBeNull();
    expect(screen.queryByRole("button", { name: "Send" })).toBeNull();
  });

  it("edits the draft before sending and keeps the editor open on failure", async () => {
    renderHub();

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const field = screen.getByRole("textbox", { name: "Opening message" });
    fireEvent.change(field, { target: { value: "Dana suggests The Corner Table on Thursday." } });

    saveDraft.mockResolvedValue({
      ok: true,
      data: {
        id: "proposal-1",
        status: "proposed",
        draftBody: "Dana suggests The Corner Table on Thursday.",
      },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    await waitFor(() => {
      expect(saveDraft).toHaveBeenCalledWith({
        threadId: "thread-shadow",
        proposalId: "proposal-1",
        draftBody: "Dana suggests The Corner Table on Thursday.",
      });
    });
    await waitFor(() => {
      expect(
        screen.getAllByText("Dana suggests The Corner Table on Thursday.").length,
      ).toBeGreaterThan(0);
    });

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    saveDraft.mockResolvedValue({
      ok: false,
      failure: { code: "network", status: 0 },
    });
    fireEvent.change(screen.getByRole("textbox", { name: "Opening message" }), {
      target: { value: "A second edit." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    expect(
      await screen.findByText(
        "The edit could not be saved. The editor stays open so nothing is lost.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("textbox", { name: "Opening message" }),
    ).toBeInTheDocument();
  });

  it("counts long content and disables Save past 4,000 characters", () => {
    renderHub();

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const field = screen.getByRole("textbox", { name: "Opening message" });
    fireEvent.change(field, { target: { value: "a".repeat(4001) } });

    expect(
      screen.getByText("Keep the opening message under 4,000 characters."),
    ).toBeInTheDocument();
    expect(screen.getByText("4001 of 4,000 characters")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  });
});

describe("Spawned thread card (Screen 8 → Spawned thread card)", () => {
  it("reports an active spawned thread with its latest activity and an open action", () => {
    renderHub({
      items: [
        proposal({
          confirmed: true,
          spawned: {
            id: "thread-spawned",
            status: "active",
            lastMessageAt: "2026-12-05T11:00:00.000Z",
            pauseCauses: [],
          },
        }),
      ],
    });

    expect(screen.getByText("With Jonas Meyer")).toBeInTheDocument();
    expect(screen.getByText("In progress")).toBeInTheDocument();
    expect(screen.getByText(/Last message .* ago/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open conversation" })).toHaveAttribute(
      "href",
      "/threads/thread-spawned",
    );
  });

  it("keeps the friend named with a retry when the thread status fails to load", () => {
    renderHub({ items: [proposal({ confirmed: true, spawned: null })] });

    expect(screen.getByText("With Jonas Meyer")).toBeInTheDocument();
    expect(screen.getByText("The conversation status did not load.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Send" })).toBeNull();
  });

  it("names the pause cause when the spawned thread is paused", () => {
    renderHub({
      items: [
        proposal({
          confirmed: true,
          spawned: {
            id: "thread-spawned",
            status: "paused",
            lastMessageAt: "2026-12-05T11:00:00.000Z",
            pauseCauses: ["safety"],
          },
        }),
      ],
    });

    expect(screen.getByText("Paused for safety review")).toBeInTheDocument();
  });

  it("reads a closed spawned thread as closed", () => {
    renderHub({
      items: [
        proposal({
          confirmed: true,
          spawned: {
            id: "thread-spawned",
            status: "closed",
            lastMessageAt: "2026-12-05T11:00:00.000Z",
            pauseCauses: [],
          },
        }),
      ],
    });

    expect(screen.getByText("Closed")).toBeInTheDocument();
  });
});

describe("Spawned approval card (Screen 8 → Approval card)", () => {
  function spawned(): ProposalView {
    return proposal({
      confirmed: true,
      spawned: {
        id: "thread-spawned",
        status: "active",
        lastMessageAt: "2026-12-05T11:00:00.000Z",
        pauseCauses: [],
      },
    });
  }

  it("surfaces a ready decision and opens it in the spawned thread", () => {
    renderHub({ items: [spawned()], approvals: [approval()] });

    expect(
      screen.getByRole("heading", {
        name: "A conversation Aster opened needs your decision",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Reserve a table for two at The Corner Table."),
    ).toBeInTheDocument();
    expect(screen.getByText("$12.00")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Review approval" }),
    ).toHaveAttribute("href", "/threads/thread-spawned#thread-approval");
  });

  it("shows an expired approval without a review action", () => {
    renderHub({
      items: [spawned()],
      approvals: [
        approval({
          approval: {
            id: "approval-1",
            status: "pending",
            expiresAt: "2026-12-05T11:00:00.000Z",
          },
        }),
      ],
    });

    expect(screen.getByText("This request expired")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Review approval" })).toBeNull();
    expect(
      screen
        .getAllByRole("link", { name: "Open conversation" })
        .some((link) => link.getAttribute("href") === "/threads/thread-spawned"),
    ).toBe(true);
  });

  it("reports a decision made inside the spawned thread", () => {
    renderHub({
      items: [spawned()],
      approvals: [
        approval({
          approval: {
            id: "approval-1",
            status: "approved",
            expiresAt: "2026-12-06T12:00:00.000Z",
          },
        }),
      ],
    });

    expect(
      screen.getByText("You approved this action in the conversation."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Review approval" })).toBeNull();
  });

  it("retries the approvals read in place when it fails", () => {
    renderHub({ items: [spawned()], approvals: [], approvalsError: true });

    expect(screen.getByText("Approvals could not load.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});
