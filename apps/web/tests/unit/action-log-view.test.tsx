import { render, screen, within } from "@testing-library/react";
import type { ComponentProps, ReactNode } from "react";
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

import { ActionLogView } from "../../app/(owner)/activity/action-log-view";
import { actionRowFor } from "../../app/(owner)/activity/format";
import { actionRecord } from "./activity-fixtures";

const latestAction = actionRowFor(
  actionRecord({
    id: "action-latest",
    description: "Book the corner table for four.",
    status: "executed",
    executedAt: "2026-12-06T10:00:00.000Z",
  }),
  "en-US",
  "Etc/UTC",
);

const olderAction = actionRowFor(
  actionRecord({
    id: "action-older",
    description: "Send the revised itinerary to Ravi.",
    status: "failed",
    costCents: 0,
    executedAt: undefined,
    createdAt: "2026-12-05T10:00:00.000Z",
  }),
  "en-US",
  "Etc/UTC",
);

function renderView(
  overrides: Partial<ComponentProps<typeof ActionLogView>> = {},
) {
  return render(
    <ActionLogView
      latest={latestAction}
      rows={[olderAction]}
      statusFilter="all"
      category={null}
      sort="newest"
      range={{ preset: "all", from: null, to: null }}
      q=""
      locale="en-US"
      cursor={null}
      nextCursor={null}
      loadError={false}
      empty={false}
      noMatch={false}
      {...overrides}
    />,
  );
}

describe("ActionLogView (Screen 15)", () => {
  it("lets the most recent action's status own the list", () => {
    renderView();

    expect(screen.getByText("Most recent action")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Book the corner table for four." }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("Executed").length).toBeGreaterThan(0);
    expect(screen.getByText("Send the revised itinerary to Ravi.")).toBeInTheDocument();

    const statusGroup = screen.getByRole("group", { name: "Filter by status" });
    expect(within(statusGroup).getByRole("link", { name: "Executed" })).toHaveAttribute(
      "href",
      "/activity?status=executed",
    );

    const categoryGroup = screen.getByRole("group", { name: "Filter by action" });
    expect(within(categoryGroup).getByRole("link", { name: "Purchase" })).toHaveAttribute(
      "href",
      "/activity?category=purchase",
    );
  });

  it("keeps the status and time visible when a description is long", () => {
    const long = actionRowFor(
      actionRecord({
        id: "action-long",
        description:
          "Send the full itinerary with the revised dates, the hotel confirmation, and the transfer details to everyone who asked for a copy.",
        status: "failed",
      }),
      "en-US",
      "Etc/UTC",
    );

    renderView({ latest: latestAction, rows: [long] });

    const description = screen.getByText(long.description);
    expect(description.className).toContain("line-clamp-2");
    expect(screen.getAllByText("Failed").length).toBeGreaterThan(0);
    expect(screen.getByText(long.timeLabel)).toBeInTheDocument();
  });

  it("shows the empty headline with a path back home", () => {
    renderView({ latest: null, rows: [], empty: true });

    expect(
      screen.getByRole("heading", { name: "No action has been recorded yet." }),
    ).toBeInTheDocument();
    const backLinks = screen.getAllByRole("link", { name: "Back to home" });
    expect(backLinks.length).toBeGreaterThan(0);
    for (const link of backLinks) {
      expect(link).toHaveAttribute("href", "/home");
    }
  });

  it("explains when the filters match nothing and clears them", () => {
    renderView({
      latest: null,
      rows: [],
      statusFilter: "failed",
      noMatch: true,
    });

    expect(
      screen.getByRole("heading", { name: "No actions match these filters." }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Clear filters" })).toHaveAttribute(
      "href",
      "/activity",
    );
  });

  it("shows an inline retry when the list fails to load", () => {
    renderView({ latest: null, rows: [], loadError: true });

    expect(screen.getByText("Actions could not load.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("keeps the filters in the cursor links", () => {
    renderView({
      statusFilter: "failed",
      category: "purchase",
      cursor: "cursor-1",
      nextCursor: "cursor-2",
    });

    expect(screen.getByRole("link", { name: "Next page" })).toHaveAttribute(
      "href",
      "/activity?status=failed&category=purchase&cursor=cursor-2",
    );
    expect(screen.getByRole("link", { name: "Back to newest" })).toHaveAttribute(
      "href",
      "/activity?status=failed&category=purchase",
    );
  });
});
