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
import { threadRowFor } from "../../app/(owner)/home/format";
import { threadItem } from "./fixtures";
import type {
  ThreadRowData,
  ThreadRowDecision,
} from "../../app/(owner)/home/thread-row";

function digest(overrides: Partial<HomeDigestView> = {}): HomeDigestView {
  return {
    timeLabel: "6:00 PM",
    digestHour: 18,
    actions: [],
    threads: [],
    waiting: { count: 0, href: null },
    hasActivity: false,
    moreHref: "/activity",
    actionsError: false,
    ...overrides,
  };
}

const shadowCard: ShadowCardView = {
  shadowName: "Umbra",
  threadHref: "/threads/thread-shadow",
  proposal: null,
};

const startShadow = async () => ({ status: "idle" as const, message: "" });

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
        digest={digest()}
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
    expect(screen.getByText("Your digest arrives around 6:00 PM.")).toBeInTheDocument();
  });

  it("shows the empty headline and invite action when nothing is waiting", () => {
    render(
      <HomeView
        displayName={undefined}
        decision={null}
        decisionError={false}
        threads={[]}
        threadsError={false}
        digest={digest({ timeLabel: null })}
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

  it("summarises today's completed actions, resolved threads, and waiting approvals", () => {
    render(
      <HomeView
        displayName="Dana"
        decision={decision}
        decisionError={false}
        threads={[row("thread-2")]}
        threadsError={false}
        digest={digest({
          actions: [
            {
              id: "action-1",
              href: "/activity/action-1",
              label: "Book the corner table for four.",
              meta: "Purchase · $12.00",
            },
          ],
          threads: [
            {
              id: "thread-3",
              href: "/threads/thread-3",
              label: "Sam Ortiz",
              meta: "That settles it. Thanks for the help.",
            },
          ],
          waiting: { count: 2, href: "/threads/thread-1" },
          hasActivity: true,
        })}
        digestError={false}
        shadow={shadowCard}
        shadowError={false}
        onStartShadow={startShadow}
        empty={false}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "Completed actions" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Book the corner table/ })).toHaveAttribute(
      "href",
      "/activity/action-1",
    );
    expect(screen.getByRole("link", { name: /Sam Ortiz/ })).toHaveAttribute(
      "href",
      "/threads/thread-3",
    );
    expect(screen.getByRole("link", { name: "2 approvals are waiting" })).toHaveAttribute(
      "href",
      "/threads/thread-1",
    );
    expect(screen.getByRole("link", { name: "View action log" })).toHaveAttribute(
      "href",
      "/activity",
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
        digest={digest()}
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
    render(<ConversationsView rows={rows} loadError={false} />);

    expect(screen.getByText("Ravi Menon")).toBeInTheDocument();
    expect(screen.getByText("Mira Chen")).toBeInTheDocument();
    expect(screen.queryByText("Sam Ortiz")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Waiting" }));
    expect(screen.getByText("Ravi Menon")).toBeInTheDocument();
    expect(screen.queryByText("Mira Chen")).not.toBeInTheDocument();
  });

  it("searches by friend or message and offers a clear action when nothing matches", () => {
    render(<ConversationsView rows={rows} loadError={false} />);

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
    render(<ConversationsView rows={[ended]} loadError={false} />);

    // A former thread is not an active one.
    expect(screen.queryByText("Sam Ortiz")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Closed" }));
    const link = screen.getByRole("link", { name: /Sam Ortiz/ });
    expect(link).toHaveAttribute("href", "/threads/ended");
    expect(link).toHaveTextContent(/Closed/);
  });

  it("shows the declared empty thread illustration and friends action", () => {
    render(<ConversationsView rows={[]} loadError={false} />);

    expect(
      screen.getByRole("img", {
        name: "Two blank message cards with an empty gap between them",
      }),
    ).toHaveAttribute("src", "/empty-thread.svg");
    expect(screen.getByRole("link", { name: "Find friends" })).toHaveAttribute(
      "href",
      "/friends",
    );
  });
});

describe("Thread row pending decision (Screen 7)", () => {
  it("leads a waiting row with the purchase decision, then the latest message", () => {
    render(
      <ConversationsView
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
    expect(screen.getByText("2 hours ago")).toBeInTheDocument();
  });

  it("shows a scheduling decision with its expiry and no cost when the action has none", () => {
    render(
      <ConversationsView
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
    render(<ConversationsView rows={[row("lapsed")]} loadError={false} />);

    expect(screen.queryByText("Waiting on you")).not.toBeInTheDocument();
    expect(
      screen.getByText("Saturday at ten works for both of us."),
    ).toBeInTheDocument();
    expect(screen.getByText("2 hours ago")).toBeInTheDocument();
  });

  it("truncates a long decision without breaking the row link or its timestamp", () => {
    const description =
      "Book the corner table for four on Saturday and ask them to hold the quiet table by the window until everyone arrives.";

    render(
      <ConversationsView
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
    expect(screen.getByText("2 hours ago")).toBeInTheDocument();
    expect(screen.getByText("Expires in 22 hours")).toBeInTheDocument();
  });
});
