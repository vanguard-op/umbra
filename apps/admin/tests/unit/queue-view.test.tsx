import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { QueueError } from "../../components/queue/queue-error";
import { DEFAULT_FILTERS, type QueueFiltersState } from "../../components/queue/params";
import { QueueView } from "../../components/queue/queue-view";
import { HOLD_ID, metrics, report } from "./fixtures";

const NOW = new Date("2026-12-05T12:00:00.000Z");

function filters(overrides: Partial<QueueFiltersState> = {}): QueueFiltersState {
  return { ...DEFAULT_FILTERS, ...overrides };
}

describe("case queue (Screen 20)", () => {
  it("lets the oldest high-priority case own the queue and keeps metrics quiet", () => {
    render(
      <QueueView
        reports={[
          report({
            id: "case-high",
            category: "self_harm",
            createdAt: "2026-12-05T09:00:00.000Z",
          }),
          report({
            id: "case-low",
            category: "spam",
            createdAt: "2026-12-05T10:00:00.000Z",
            holdId: null,
          }),
        ]}
        metrics={metrics()}
        filters={filters()}
        nextCursor={null}
        now={NOW}
      />,
    );

    expect(screen.getByText("Oldest high-priority case")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Self-harm", level: 2 }),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "More cases" })).toBeInTheDocument();
    expect(screen.getByText("3h")).toBeInTheDocument();
    expect(screen.getByText("hold-91c2")).toBeInTheDocument();

    const counts = screen.getByRole("region", { name: "Queue metrics" });
    expect(within(counts).getByText("Open cases")).toBeInTheDocument();
    expect(within(counts).getByText("4")).toBeInTheDocument();
    expect(within(counts).getByText("Safety holds")).toBeInTheDocument();
    expect(within(counts).getByText("2")).toBeInTheDocument();
    expect(within(counts).getByText("Failed actions")).toBeInTheDocument();
    expect(within(counts).getByText("1")).toBeInTheDocument();
  });

  it("keeps the oldest high-priority case as the lead when rows are newest first", () => {
    render(
      <QueueView
        reports={[
          report({
            id: "case-high",
            category: "self_harm",
            createdAt: "2026-12-05T09:00:00.000Z",
          }),
          report({
            id: "case-low",
            category: "spam",
            createdAt: "2026-12-05T10:00:00.000Z",
            holdId: null,
          }),
        ]}
        metrics={metrics()}
        filters={filters({ sort: "newest" })}
        nextCursor={null}
        now={NOW}
      />,
    );

    expect(screen.getByText("Oldest high-priority case")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Self-harm", level: 2 }),
    ).toBeInTheDocument();
  });

  it("explains a clear queue with its last refresh time", () => {
    render(
      <QueueView
        reports={[]}
        metrics={metrics()}
        filters={filters()}
        nextCursor={null}
        now={NOW}
      />,
    );

    expect(screen.getByText("The queue is clear")).toBeInTheDocument();
    expect(screen.getByText(/Last refreshed/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Refresh queue" })).toHaveAttribute(
      "href",
      "/admin",
    );
  });

  it("shows a zero-count no-match state for a filter that returns nothing", () => {
    render(
      <QueueView
        reports={[report({ id: "case-low", category: "spam" })]}
        metrics={metrics()}
        filters={filters({ priority: "high" })}
        nextCursor={null}
        now={NOW}
      />,
    );

    expect(screen.getByText("No cases match these filters")).toBeInTheDocument();
    expect(screen.getByText(/0 cases match these filters/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Clear filters" })).toHaveAttribute(
      "href",
      "/admin",
    );
  });

  it("keeps a cursor load on the current filter set", () => {
    render(
      <QueueView
        reports={[report({ id: "case-1" })]}
        metrics={metrics()}
        filters={filters({ status: "open" })}
        nextCursor="cursor-2"
        now={NOW}
      />,
    );

    expect(screen.getByRole("link", { name: "Load more cases" })).toHaveAttribute(
      "href",
      `/admin?status=open&cursor=cursor-2`,
    );
    expect(screen.getByText(HOLD_ID)).toBeInTheDocument();
  });

  it("renders an inline error with retry", () => {
    render(<QueueError code="network" retryHref="/admin?status=open" />);

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Queue unavailable");
    expect(alert).toHaveTextContent("could not reach the case service");
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/admin?status=open",
    );
  });
});
