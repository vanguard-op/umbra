import { fireEvent, render, screen } from "@testing-library/react";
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

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch: vi.fn(),
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

import {
  HomeView,
  type HomeDecisionView,
  type HomeDigestView,
} from "../../app/(owner)/home/home-view";
import type { ShadowCardView } from "../../app/(owner)/home/shadow-card";
import { ConversationsView } from "../../app/(owner)/home/conversations-view";
import type { ShadowRowView } from "../../app/(owner)/home/shadow-row";
import { threadRowFor } from "../../app/(owner)/home/format";
import { threadItem } from "./fixtures";
import type {
  ThreadRowData,
  ThreadRowDecision,
} from "../../app/(owner)/home/thread-row";

function newestDigest(
  counts: Partial<{
    pendingApproval: number;
    resolvedThread: number;
    executedAction: number;
    unfinished: number;
  }> = {},
): HomeDigestView {
  return {
    kind: "newest",
    counts: {
      pendingApproval: 0,
      resolvedThread: 0,
      executedAction: 0,
      unfinished: 0,
      ...counts,
    },
    builtLabel: "Dec 9, 6:02 PM",
  };
}

const shadowCard: ShadowCardView = {
  shadowName: "Umbra",
  threadHref: "/threads/thread-shadow",
  proposal: null,
};

const startShadow = async () => ({ status: "idle" as const, message: "" });

const shadowRow: ShadowRowView = {
  shadowName: "Umbra",
  href: "/threads/thread-shadow?focus=intent",
  state: "quiet",
  stateLabel: "All quiet",
  detail: "Nothing is waiting on you.",
  timeLabel: "2 hours ago",
  timeIso: "2026-12-05T10:00:00.000Z",
  error: false,
};

const talkToShadow = async () => ({ status: "idle" as const, message: "" });

/** The pinned shadow row travels with every Conversations render (Screen 7). */
function Conversations(props: {
  readonly rows: readonly ThreadRowData[];
  readonly loadError?: boolean;
  readonly shadow?: ShadowRowView;
}) {
  return (
    <ConversationsView
      rows={props.rows}
      shadow={props.shadow ?? shadowRow}
      onTalkToShadow={talkToShadow}
      loadError={props.loadError ?? false}
    />
  );
}

const decision: HomeDecisionView = {
  threadId: "thread-1",
  description: "Book the corner table for four on Saturday.",
  categoryLabel: "Purchase",
  costLabel: "$12.00",
  riskLabel: "Needs your check",
  riskTone: "warning",
  expiresLabel: "Expires in 22 hours",
  count: 1,
};

function row(id: string, options: Partial<ThreadRowData> = {}): ThreadRowData {
  const waiting = options.waiting ?? false;
  const name = options.name ?? "Mira Chen";
  const statusLabel = options.statusLabel ?? (waiting ? "Waiting on you" : "In progress");
  return {
    href: `/threads/${id}`,
    name,
    preview: options.preview ?? "Saturday at ten works for both of us.",
    timeLabel: options.timeLabel ?? "2 hours ago",
    timeIso: "2026-12-05T10:00:00.000Z",
    status: options.status ?? "active",
    statusLabel,
    statusTone: options.statusTone ?? (waiting ? "accent" : null),
    waiting,
    decision: options.decision ?? null,
    spawnedLabel: options.spawnedLabel ?? null,
    ariaLabel: options.ariaLabel ?? `Open conversation with ${name}. ${statusLabel}.`,
  };
}

describe("HomeView (Screen 6)", () => {
  it("puts the decision card first and links it to the waiting thread", () => {
    render(
      <HomeView
        displayName="Dana"
        decision={decision}
        decisionError={false}
        threads={[row("thread-2")]}
        threadsError={false}
        digest={newestDigest({ pendingApproval: 1 })}
        digestError={false}
        shadow={shadowCard}
        shadowError={false}
        onStartShadow={startShadow}
        empty={false}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "Book the corner table for four on Saturday." }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Review approvals" })).toHaveAttribute(
      "href",
      "/threads/thread-1",
    );
    expect(screen.getByRole("heading", { name: "Active threads" })).toBeInTheDocument();
    expect(screen.getByText("Built Dec 9, 6:02 PM")).toBeInTheDocument();
  });

  it("shows the empty headline and invite action when nothing is waiting", () => {
    render(
      <HomeView
        displayName={undefined}
        decision={null}
        decisionError={false}
        threads={[]}
        threadsError={false}
        digest={{ kind: "empty", nextHourLabel: "6:00 PM", enabled: true }}
        digestError={false}
        shadow={{ ...shadowCard, threadHref: null }}
        shadowError={false}
        onStartShadow={startShadow}
        empty
      />,
    );

    expect(screen.getByRole("heading", { name: "Nothing needs you yet." })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Invite a friend" })).toHaveAttribute(
      "href",
      "/friends/invite",
    );
  });

  it("shows the digest's category counts and opens the digest", () => {
    render(
      <HomeView
        displayName="Dana"
        decision={decision}
        decisionError={false}
        threads={[row("thread-2")]}
        threadsError={false}
        digest={newestDigest({
          pendingApproval: 2,
          resolvedThread: 1,
          executedAction: 1,
        })}
        digestError={false}
        shadow={shadowCard}
        shadowError={false}
        onStartShadow={startShadow}
        empty={false}
      />,
    );

    expect(screen.getByText("Waiting on you")).toBeInTheDocument();
    expect(screen.getByText("Resolved conversations")).toBeInTheDocument();
    expect(screen.getByText("Completed actions")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open your digest" })).toHaveAttribute(
      "href",
      "/digest",
    );
  });

  it("shows a held digest with the resume time and its counts", () => {
    render(
      <HomeView
        displayName="Dana"
        decision={null}
        decisionError={false}
        threads={[row("thread-2")]}
        threadsError={false}
        digest={{
          kind: "held",
          counts: {
            pendingApproval: 1,
            resolvedThread: 0,
            executedAction: 0,
            unfinished: 0,
          },
          resumeLabel: "7:00 AM",
        }}
        digestError={false}
        shadow={shadowCard}
        shadowError={false}
        onStartShadow={startShadow}
        empty={false}
      />,
    );

    expect(
      screen.getByText("Your digest is waiting for your quiet hours to end."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Delivery resumes at 7:00 AM. Its items are ready to read now."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open your digest" })).toHaveAttribute(
      "href",
      "/digest",
    );
  });

  it("shows a failed digest and opens the digest screen to retry", () => {
    render(
      <HomeView
        displayName="Dana"
        decision={null}
        decisionError={false}
        threads={[row("thread-2")]}
        threadsError={false}
        digest={{ kind: "failed" }}
        digestError={false}
        shadow={shadowCard}
        shadowError={false}
        onStartShadow={startShadow}
        empty={false}
      />,
    );

    expect(screen.getByText("Your last digest could not be built.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open your digest to retry" })).toHaveAttribute(
      "href",
      "/digest",
    );
  });

  it("shows when the next digest is due and opens the notification settings", () => {
    render(
      <HomeView
        displayName="Dana"
        decision={null}
        decisionError={false}
        threads={[row("thread-2")]}
        threadsError={false}
        digest={{ kind: "empty", nextHourLabel: "6:00 PM", enabled: true }}
        digestError={false}
        shadow={shadowCard}
        shadowError={false}
        onStartShadow={startShadow}
        empty={false}
      />,
    );

    expect(screen.getByText("Your first digest arrives around 6:00 PM.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Notification settings" })).toHaveAttribute(
      "href",
      "/settings",
    );
  });

  it("keeps the rest of the screen usable when one section fails", () => {
    render(
      <HomeView
        displayName="Dana"
        decision={null}
        decisionError
        threads={[row("thread-2")]}
        threadsError={false}
        digest={newestDigest()}
        digestError={false}
        shadow={shadowCard}
        shadowError={false}
        onStartShadow={startShadow}
        empty={false}
      />,
    );

    expect(screen.getByText("Approvals could not load.")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Active threads" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });
});

const purchaseDecision: ThreadRowDecision = {
  description: "Book the corner table for four on Saturday.",
  categoryLabel: "Purchase",
  costLabel: "$12.00",
  expiresLabel: "Expires in 22 hours",
};

describe("ConversationsView (Screen 7)", () => {
  const rows = [
    row("waiting", {
      name: "Ravi Menon",
      waiting: true,
      statusTone: "accent",
      statusLabel: "Waiting on you",
      decision: purchaseDecision,
    }),
    row("quiet", { name: "Mira Chen" }),
    row("closed", {
      name: "Sam Ortiz",
      status: "closed",
      statusLabel: "Closed",
      statusTone: "neutral",
    }),
  ];

  it("lists open threads by default and filters to the waiting row", () => {
    render(<Conversations rows={rows} loadError={false} />);

    expect(screen.getByText("Ravi Menon")).toBeInTheDocument();
    expect(screen.getByText("Mira Chen")).toBeInTheDocument();
    expect(screen.queryByText("Sam Ortiz")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Waiting" }));
    expect(screen.getByText("Ravi Menon")).toBeInTheDocument();
    expect(screen.queryByText("Mira Chen")).not.toBeInTheDocument();
  });

  it("searches by friend or message and offers a clear action when nothing matches", () => {
    render(<Conversations rows={rows} loadError={false} />);

    const search = screen.getByLabelText("Search conversations");
    fireEvent.change(search, { target: { value: "Saturday" } });
    expect(screen.getByText("Ravi Menon")).toBeInTheDocument();
    expect(screen.getByText("Mira Chen")).toBeInTheDocument();

    fireEvent.change(search, { target: { value: "nothing here" } });
    expect(screen.getByRole("heading", { name: "No conversation matches." })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
    expect(screen.getByText("Ravi Menon")).toBeInTheDocument();
  });

  it("files an ended thread under Closed and opens the read-only thread", () => {
    const ended = threadRowFor(
      threadItem("ended", "2026-12-05T10:00:00.000Z", { name: "Sam Ortiz" }),
      new Date("2026-12-05T12:00:00.000Z"),
      "en-US",
      "me",
      { ended: true },
    );
    render(<Conversations rows={[ended]} loadError={false} />);

    // A former thread is not an active one.
    expect(screen.queryByText("Sam Ortiz")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Closed" }));
    const link = screen.getByRole("link", { name: /Sam Ortiz/ });
    expect(link).toHaveAttribute("href", "/threads/ended");
    expect(link).toHaveTextContent(/Closed/);
  });

  it("shows the declared empty thread illustration and the talk-to-shadow action", () => {
    render(
      <Conversations
        rows={[]}
        shadow={{ ...shadowRow, href: null }}
      />,
    );

    expect(
      screen.getByRole("img", {
        name: "Two blank message cards with an empty gap between them",
      }),
    ).toHaveAttribute("src", "/empty-thread.svg");
    expect(
      screen.getByRole("button", { name: "Talk to Umbra" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Find friends" })).toBeNull();
  });

  it("pins the shadow row above a With friends section and opens it at the intent composer", () => {
    render(<Conversations rows={rows} />);

    expect(
      screen.getByRole("heading", { name: "With friends" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /Open your conversation with Umbra/ }),
    ).toHaveAttribute("href", "/threads/thread-shadow?focus=intent");
    expect(screen.getByText("All quiet")).toBeInTheDocument();
    expect(screen.getByText("Nothing is waiting on you.")).toBeInTheDocument();
  });

  it("offers the + action as the second way into the shadow conversation", () => {
    render(<Conversations rows={rows} />);

    expect(
      screen.getByRole("link", { name: "Talk to Umbra" }),
    ).toHaveAttribute("href", "/threads/thread-shadow?focus=intent");
  });

  it("offers Talk to Umbra under With friends when no friend thread exists", () => {
    render(<Conversations rows={[]} />);

    expect(
      screen.getByText(/Ask Umbra to arrange one/),
    ).toBeInTheDocument();
    expect(
      screen.getAllByRole("link", { name: "Talk to Umbra" }).length,
    ).toBeGreaterThan(0);
  });
});

describe("Thread row pending decision (Screen 7)", () => {
  it("leads a waiting row with the purchase decision, then the latest message", () => {
    render(
      <Conversations
        rows={[
          row("waiting", {
            name: "Ravi Menon",
            waiting: true,
            decision: purchaseDecision,
          }),
        ]}
        loadError={false}
      />,
    );

    const link = screen.getByRole("link", { name: /Ravi Menon/ });
    expect(link).toHaveAttribute("href", "/threads/waiting");
    expect(link).toHaveTextContent(
      /Book the corner table for four on Saturday\..*Purchase.*\$12\.00.*Expires in 22 hours.*Saturday at ten works for both of us\./,
    );
    expect(screen.getByText("Waiting on you")).toBeInTheDocument();
    expect(screen.getAllByText("2 hours ago").length).toBeGreaterThan(0);
  });

  it("shows a scheduling decision with its expiry and no cost when the action has none", () => {
    render(
      <Conversations
        rows={[
          row("scheduling", {
            name: "Mira Chen",
            waiting: true,
            decision: {
              description: "Move the dentist appointment to Thursday.",
              categoryLabel: "Scheduling",
              costLabel: null,
              expiresLabel: "Expires in 6 hours",
            },
          }),
        ]}
        loadError={false}
      />,
    );

    expect(screen.getByText("Scheduling")).toBeInTheDocument();
    expect(screen.getByText("Expires in 6 hours")).toBeInTheDocument();
    expect(screen.queryByText("No cost")).not.toBeInTheDocument();
    expect(
      screen.getByText("Move the dentist appointment to Thursday."),
    ).toBeInTheDocument();
  });

  it("falls back to the latest message and time when no approval is pending", () => {
    render(<Conversations rows={[row("lapsed")]} loadError={false} />);

    expect(screen.queryByText("Waiting on you")).not.toBeInTheDocument();
    expect(
      screen.getByText("Saturday at ten works for both of us."),
    ).toBeInTheDocument();
    expect(screen.getAllByText("2 hours ago").length).toBeGreaterThan(0);
  });

  it("truncates a long decision without breaking the row link or its timestamp", () => {
    const description =
      "Book the corner table for four on Saturday and ask them to hold the quiet table by the window until everyone arrives.";

    render(
      <Conversations
        rows={[
          row("waiting", {
            name: "Ravi Menon",
            waiting: true,
            decision: { ...purchaseDecision, description },
          }),
        ]}
        loadError={false}
      />,
    );

    expect(screen.getByText(description)).toHaveClass("line-clamp-2");
    expect(screen.getByRole("link", { name: /Ravi Menon/ })).toHaveAttribute(
      "href",
      "/threads/waiting",
    );
    expect(screen.getAllByText("2 hours ago").length).toBeGreaterThan(0);
    expect(screen.getByText("Expires in 22 hours")).toBeInTheDocument();
  });
});
