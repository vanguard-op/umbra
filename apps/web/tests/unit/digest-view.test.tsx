import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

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
  DigestView,
  type DigestViewProps,
} from "../../app/(owner)/digest/digest-view";
import type {
  DigestEarlierView,
  DigestGroupView,
  DigestRowView,
} from "../../app/(owner)/digest/format";
import type { DigestCategory } from "../../lib/digest";

function row(overrides: Partial<DigestRowView> = {}): DigestRowView {
  return {
    id: "row-1",
    href: "/threads/thread-1",
    headline: "Mira Chen",
    detail: "Closed",
    timeLabel: "2 hours ago",
    timeIso: "2026-12-08T16:00:00.000Z",
    waitLabel: null,
    stale: false,
    unavailable: false,
    openLabel: "Open conversation with Mira Chen. Closed.",
    ...overrides,
  };
}

function group(
  category: DigestCategory,
  label: string,
  count: number,
  rows: readonly DigestRowView[],
): DigestGroupView {
  return { category, label, count, rows };
}

function props(overrides: Partial<DigestViewProps> = {}): DigestViewProps {
  return {
    status: "ready",
    period: "Dec 8, 6:00 PM – Dec 9, 6:00 PM",
    built: "Built Dec 9, 6:02 PM",
    groups: [],
    totalItems: 0,
    held: false,
    heldResumeLabel: null,
    emptyDay: false,
    earlier: [],
    olderSelected: false,
    empty: null,
    digestHour: 18,
    onRetry: async () => ({ ok: true }),
    ...overrides,
  };
}

const groups: readonly DigestGroupView[] = [
  group("pending_approval", "Waiting on you", 1, [
    row({
      id: "row-approval",
      href: "/activity/action-1",
      headline: "Book the corner table for four.",
      detail: "Stripe · Pending",
      waitLabel: "Waiting 2 days",
      stale: true,
      openLabel: "Open action. Pending. Book the corner table for four.",
    }),
  ]),
  group("resolved_thread", "Resolved conversations", 1, [
    row({ id: "row-thread", headline: "Mira Chen" }),
  ]),
  group("executed_action", "Completed actions", 1, [
    row({
      id: "row-action",
      href: "/activity/action-2",
      headline: "Send the confirmation email.",
      detail: "Email · Executed",
      openLabel: "Open action. Executed. Send the confirmation email.",
    }),
  ]),
];

function earlier(overrides: Partial<DigestEarlierView> = {}): DigestEarlierView {
  return {
    id: "digest-earlier",
    href: "/digest?digest=digest-earlier",
    label: "Dec 7, 2026",
    builtLabel: "Dec 8, 6:02 PM",
    selected: false,
    ...overrides,
  };
}

beforeEach(() => {
  Object.defineProperty(navigator, "onLine", { configurable: true, value: true });
});

describe("DigestView (Screen 27)", () => {
  it("shows the period, every category count, and both link targets", () => {
    render(<DigestView {...props({ groups, totalItems: 3 })} />);

    expect(screen.getByText("Dec 8, 6:00 PM – Dec 9, 6:00 PM")).toBeInTheDocument();
    expect(screen.getByText("Built Dec 9, 6:02 PM")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Waiting on you" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Resolved conversations" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Completed actions" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Book the corner table/ })).toHaveAttribute(
      "href",
      "/activity/action-1",
    );
    expect(screen.getByRole("link", { name: /Mira Chen/ })).toHaveAttribute(
      "href",
      "/threads/thread-1",
    );
    expect(screen.getByRole("link", { name: /Send the confirmation email/ })).toHaveAttribute(
      "href",
      "/activity/action-2",
    );
    expect(screen.getByRole("link", { name: "Open the full action log" })).toHaveAttribute(
      "href",
      "/activity",
    );
  });

  it("leads with a stale approval and names how long it has waited", () => {
    render(<DigestView {...props({ groups, totalItems: 3 })} />);

    expect(screen.getByText("Waiting over a day")).toBeInTheDocument();
    expect(screen.getByText("Waiting 2 days")).toBeInTheDocument();
    const headings = screen.getAllByRole("heading", { level: 2 });
    expect(headings[0]).toHaveTextContent("Dec 8, 6:00 PM – Dec 9, 6:00 PM");
    expect(headings[1]).toHaveTextContent("Waiting on you");
  });

  it("keeps every item readable while the digest is held by quiet hours", () => {
    render(
      <DigestView
        {...props({
          groups,
          totalItems: 3,
          held: true,
          heldResumeLabel: "7:00 AM",
        })}
      />,
    );

    expect(
      screen.getByText("Your digest is waiting for your quiet hours to end."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Delivery resumes at 7:00 AM. Every item below is ready to read now."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Mira Chen/ })).toBeInTheDocument();
  });

  it("shows the failed notice, no items, and a retry control", () => {
    render(<DigestView {...props({ status: "failed" })} />);

    expect(screen.getByText("Your digest could not be built.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Retry digest" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Waiting on you" })).not.toBeInTheDocument();
  });

  it("shows when the next digest is due before one has arrived", () => {
    render(
      <DigestView
        {...props({
          status: "empty",
          period: null,
          built: null,
          empty: { nextHourLabel: "6:00 PM", enabled: true },
        })}
      />,
    );

    expect(screen.getByRole("heading", { name: "No digest has arrived yet." })).toBeInTheDocument();
    expect(screen.getByText("Your first digest arrives around 6:00 PM.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Notification settings" })).toHaveAttribute(
      "href",
      "/settings",
    );
  });

  it("shows the empty day beside the last digest", () => {
    render(
      <DigestView
        {...props({
          groups: [groups[1]],
          totalItems: 1,
          emptyDay: true,
        })}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "Nothing needed your shadow in this period." }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "No digest was built, so no notification was sent. Your last digest is below.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Mira Chen/ })).toBeInTheDocument();
  });

  it("shows an inline error with a retry when the digest fails to load", () => {
    render(<DigestView {...props({ status: "error", period: null, built: null })} />);

    expect(screen.getByText("Your digest could not load.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("collapses more than 20 items into counted category groups", () => {
    render(
      <DigestView
        {...props({
          groups: [
            group("pending_approval", "Waiting on you", 12, [
              row({ id: "a", href: "/activity/a", headline: "A waiting approval." }),
            ]),
            group("executed_action", "Completed actions", 9, [
              row({ id: "b", href: "/activity/b", headline: "A completed action." }),
            ]),
          ],
          totalItems: 21,
        })}
      />,
    );

    expect(screen.getByText("Open a category to see every item.")).toBeInTheDocument();
    expect(screen.getByText("12 items")).toBeInTheDocument();
    expect(screen.getByText("9 items")).toBeInTheDocument();
    expect(document.querySelectorAll("details")).toHaveLength(2);
  });

  it("shows an unavailable item without a link", () => {
    render(
      <DigestView
        {...props({
          groups: [
            group("unfinished", "Unfinished", 1, [
              row({
                id: "gone",
                href: null,
                headline: "No longer available",
                detail: null,
                unavailable: true,
              }),
            ]),
          ],
          totalItems: 1,
        })}
      />,
    );

    expect(screen.getByText("No longer available")).toBeInTheDocument();
    expect(
      screen.getByText("The conversation or action behind this item is gone. Nothing opens."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "No longer available" })).not.toBeInTheDocument();
  });

  it("lists earlier digests and offers the latest when an older one is open", () => {
    render(
      <DigestView
        {...props({
          groups,
          totalItems: 3,
          earlier: [earlier()],
          olderSelected: true,
        })}
      />,
    );

    expect(screen.getByText("Earlier digests")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open the digest from Dec 7, 2026" })).toHaveAttribute(
      "href",
      "/digest?digest=digest-earlier",
    );
    expect(screen.getByRole("link", { name: "Back to the latest digest" })).toHaveAttribute(
      "href",
      "/digest",
    );
  });

  it("hides the earlier selector when only one digest exists", () => {
    render(<DigestView {...props({ groups, totalItems: 3 })} />);

    expect(screen.queryByText("Earlier digests")).not.toBeInTheDocument();
  });

  it("shows the cached digest with a stale notice when offline", () => {
    Object.defineProperty(navigator, "onLine", { configurable: true, value: false });
    render(<DigestView {...props({ groups, totalItems: 3 })} />);

    expect(screen.getByText("You're offline")).toBeInTheDocument();
    expect(
      screen.getByText("Showing the last digest you loaded. It may be out of date."),
    ).toBeInTheDocument();
  });
});
