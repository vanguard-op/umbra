import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { TelemetryEvent } from "@umbra/core";

import { HomeView, type HomeViewProps } from "../../app/(owner)/home/home-view";
import { TelemetryProvider } from "../../lib/telemetry";
import type { WebTelemetryTransport } from "../../lib/telemetry/transport";
import { approvalItem, threadItem } from "./fixtures";

const NOW = new Date("2026-12-05T12:00:00.000Z");

function renderHome(overrides: Partial<HomeViewProps> = {}) {
  const events: TelemetryEvent[] = [];
  const transport: WebTelemetryTransport = {
    send(event) {
      events.push(event);
    },
    sendError() {},
  };

  const result = render(
    <TelemetryProvider consent transport={transport}>
      <HomeView
        displayName="Dana Whitfield"
        locale="en-US"
        approvals={[]}
        threads={[]}
        approvalsError={false}
        threadsError={false}
        now={NOW}
        {...overrides}
      />
    </TelemetryProvider>,
  );

  return { events, ...result };
}

describe("HomeView", () => {
  it("makes the soonest decision the first view and lists only recent threads", () => {
    renderHome({
      approvals: [
        approvalItem(
          "approval-late",
          "2026-12-06T12:00:00.000Z",
          "thread-late",
          "Book the later table",
        ),
        approvalItem(
          "approval-soon",
          "2026-12-05T18:00:00.000Z",
          "thread-soon",
          "Confirm the deposit",
        ),
      ],
      threads: [
        threadItem("thread-recent", "2026-12-05T10:00:00.000Z", {
          name: "Ravi Menon",
          body: "Saturday at ten works for both of us.",
        }),
        threadItem("thread-old", "2026-11-20T10:00:00.000Z", {
          name: "Mira Chen",
          body: "Old plan",
        }),
      ],
    });

    expect(
      screen.getByRole("heading", { level: 1, name: "Welcome back, Dana Whitfield" }),
    ).toBeVisible();
    expect(screen.getByText("Needs your decision")).toBeVisible();
    expect(
      screen.getByRole("heading", { level: 2, name: "Confirm the deposit" }),
    ).toBeVisible();
    expect(screen.queryByText("Book the later table")).toBeNull();

    const review = screen.getByRole("link", { name: "Review approvals (2)" });
    expect(review).toHaveAttribute("href", "/threads/thread-soon");

    expect(screen.getByText("Ravi Menon")).toBeVisible();
    expect(screen.getByText("Saturday at ten works for both of us.")).toBeVisible();
    expect(screen.queryByText("Mira Chen")).toBeNull();
  });

  it("shows the declared empty state when nothing needs the owner", () => {
    renderHome();

    expect(
      screen.getByRole("heading", { level: 2, name: "Nothing needs you yet." }),
    ).toBeVisible();
    const invites = screen.getAllByRole("link", { name: "Invite a friend" });
    expect(invites).toHaveLength(1);
    expect(invites[0]).toHaveAttribute("href", "/friends/invite");
    expect(screen.queryByText("Active threads")).toBeNull();
  });

  it("keeps threads usable when approvals fail and offers an inline retry", () => {
    renderHome({
      approvalsError: true,
      threads: [threadItem("thread-1", "2026-12-05T11:00:00.000Z")],
    });

    expect(screen.getByRole("alert")).toHaveTextContent("Approvals could not load.");
    expect(screen.getByText("Ravi Menon")).toBeVisible();
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute("href", "/home");
  });

  it("keeps the decision card when the thread list fails", () => {
    renderHome({
      threadsError: true,
      approvals: [
        approvalItem(
          "approval-1",
          "2026-12-05T18:00:00.000Z",
          "thread-1",
          "Confirm the deposit",
        ),
      ],
    });

    expect(screen.getByRole("alert")).toHaveTextContent("Active threads could not load.");
    expect(screen.getByRole("link", { name: "Review approvals" })).toBeVisible();
  });

  it("shows the recent-thread empty line when approvals exist but threads are old", () => {
    renderHome({
      approvals: [
        approvalItem(
          "approval-1",
          "2026-12-05T18:00:00.000Z",
          "thread-1",
          "Confirm the deposit",
        ),
      ],
      threads: [threadItem("thread-old", "2026-11-20T10:00:00.000Z")],
    });

    expect(screen.getByText("No conversation in the last seven days.")).toBeVisible();
    expect(screen.getByRole("link", { name: "See your friends" })).toHaveAttribute(
      "href",
      "/friends",
    );
  });

  it("reports thread_opened from the decision card for the approval's thread", async () => {
    const { events } = renderHome({
      approvals: [
        approvalItem(
          "approval-1",
          "2026-12-05T18:00:00.000Z",
          "thread-paused",
          "Confirm the deposit",
        ),
      ],
      threads: [
        threadItem("thread-paused", "2026-11-20T10:00:00.000Z", {
          status: "paused",
          kind: "owner_shadow",
        }),
      ],
    });

    const cancelNavigation = (event: Event) => event.preventDefault();
    document.addEventListener("click", cancelNavigation, { capture: true, once: true });
    fireEvent.click(screen.getByRole("link", { name: "Review approvals" }));

    await waitFor(() => expect(events).toHaveLength(1));
    expect(events[0]?.name).toBe("thread_opened");
    expect(events[0]?.payload).toEqual({ kind: "owner_shadow" });
  });
});
