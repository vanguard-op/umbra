import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { TelemetryEvent } from "@umbra/core";

import {
  ConversationsSkeleton,
  ConversationsView,
  type ConversationsViewProps,
} from "../../app/(owner)/home/conversations-view";
import { TelemetryProvider } from "../../lib/telemetry";
import type { WebTelemetryTransport } from "../../lib/telemetry/transport";
import { threadItem } from "./fixtures";

const NOW = new Date("2026-12-05T12:00:00.000Z");

function renderConversations(overrides: Partial<ConversationsViewProps> = {}) {
  const events: TelemetryEvent[] = [];
  const transport: WebTelemetryTransport = {
    send(event) {
      events.push(event);
    },
    sendError() {},
  };

  const result = render(
    <TelemetryProvider consent transport={transport}>
      <ConversationsView
        threads={[]}
        error={false}
        query=""
        tab="active"
        nextCursor={null}
        locale="en-US"
        now={NOW}
        {...overrides}
      />
    </TelemetryProvider>,
  );

  return { events, ...result };
}

describe("ConversationsView", () => {
  it("puts the waiting row first, keeps the timestamp, and truncates the last message to two lines", () => {
    const longBody =
      "The restaurant has two tables left and we still need to confirm the time before the deposit closes this evening.";
    renderConversations({
      threads: [
        threadItem("thread-regular", "2026-12-05T11:00:00.000Z", {
          name: "Ravi Menon",
          body: "Saturday at ten works.",
        }),
        threadItem("thread-waiting", "2026-12-05T10:00:00.000Z", {
          name: "Mira Chen",
          waitingForOwner: true,
          body: longBody,
        }),
      ],
    });

    const rows = screen.getAllByRole("link", { name: /^Open conversation with / });
    expect(rows[0]).toHaveAccessibleName(
      "Open conversation with Mira Chen. Waiting on you.",
    );
    expect(within(rows[0] as HTMLElement).getByText(longBody)).toHaveClass("line-clamp-2");
    expect(within(rows[0] as HTMLElement).getByText("Waiting on you")).toBeVisible();
    expect(within(rows[0] as HTMLElement).getByText("2 hours ago")).toBeVisible();
    expect(rows[0]).toHaveAttribute("href", "/threads/thread-waiting");
  });

  it("keeps search and filter state in the URL and marks the active tab", () => {
    const { container } = renderConversations({ query: "dinner", tab: "waiting" });

    expect(screen.getByLabelText("Search conversations")).toHaveValue("dinner");
    expect(screen.getByRole("link", { name: "Waiting" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(screen.getByRole("link", { name: "Active" })).toHaveAttribute(
      "href",
      "/threads?tab=active&q=dinner",
    );

    const form = container.querySelector("form");
    expect(form).toHaveAttribute("method", "get");
    expect(form).toHaveAttribute("action", "/threads");
    expect(form?.querySelector('input[name="tab"]')).toHaveValue("waiting");
  });

  it("explains that no conversation matches a filtered list", () => {
    renderConversations({ query: "dinner" });

    expect(
      screen.getByRole("heading", { level: 2, name: "No conversation matches." }),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "Clear filters" })).toHaveAttribute(
      "href",
      "/threads",
    );
  });

  it("uses the declared empty-thread illustration and links to Friends when no thread exists", () => {
    renderConversations();

    expect(screen.getByAltText(/Two blank message cards/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Find friends" })).toHaveAttribute(
      "href",
      "/friends",
    );
  });

  it("fails inline with a retry and leaves the search and filters usable", () => {
    renderConversations({ error: true });

    expect(screen.getByRole("alert")).toHaveTextContent("Conversations could not load.");
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/threads?tab=active",
    );
    expect(screen.getByLabelText("Search conversations")).toBeVisible();
  });

  it("offers the next cursor page with the current filters", () => {
    renderConversations({
      threads: [threadItem("thread-1", "2026-12-05T11:00:00.000Z")],
      tab: "closed",
      query: "dinner",
      nextCursor: "cursor-2",
    });

    expect(screen.getByRole("link", { name: "Next page" })).toHaveAttribute(
      "href",
      "/threads?tab=closed&cursor=cursor-2&q=dinner",
    );
  });

  it("renders five skeleton rows for the declared loading state", () => {
    render(
      <TelemetryProvider consent>
        <ConversationsSkeleton />
      </TelemetryProvider>,
    );

    expect(screen.getAllByTestId("thread-skeleton-row")).toHaveLength(5);
    expect(screen.getByRole("status")).toHaveTextContent("Loading conversations");
  });
});
