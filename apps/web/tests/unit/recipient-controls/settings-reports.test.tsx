import { render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { Report } from "../../../app/(owner)/settings/format";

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

import { ReportsSection } from "../../../app/(owner)/settings/reports-section";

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
    createdAt: "2026-12-05T10:00:00.000Z",
    ...overrides,
  };
}

function renderSection(options: {
  reports?: Report[];
  loadFailed?: boolean;
} = {}) {
  return render(
    <ReportsSection
      reports={options.reports ?? [report()]}
      threadNames={{ "thread-1": "Mira Chen" }}
      locale="en-US"
      timeZone="Etc/UTC"
      loadFailed={options.loadFailed ?? false}
    />,
  );
}

afterEach(() => {
  Object.defineProperty(navigator, "onLine", { configurable: true, value: true });
});

describe("Settings reports section (Screen 18, FEAT-010)", () => {
  it("lists an open report with its thread, category, filed time, status, and outcome", () => {
    renderSection();

    expect(screen.getByRole("heading", { name: "Your reports" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Mira Chen" })).toHaveAttribute(
      "href",
      "/threads/thread-1",
    );
    expect(screen.getByText("Harassment")).toBeInTheDocument();
    expect(screen.getByText("Open")).toBeInTheDocument();
    expect(
      screen.getByText("We received your report and will review it."),
    ).toBeInTheDocument();
    expect(screen.getByText("Filed")).toBeInTheDocument();
  });

  it("shows the in-review outcome for a triaged case", () => {
    renderSection({ reports: [report({ status: "triaged" })] });

    expect(screen.getByText("In review")).toBeInTheDocument();
    expect(screen.getByText("A reviewer is looking into your report.")).toBeInTheDocument();
  });

  it("shows a resolved case with action and its resolution date", () => {
    renderSection({
      reports: [
        report({ status: "resolved", resolvedAt: "2026-12-06T08:30:00.000Z" }),
      ],
    });

    expect(screen.getAllByText("Resolved").length).toBeGreaterThan(0);
    expect(screen.getByText("We reviewed your report and took action.")).toBeInTheDocument();
    expect(screen.getByText("Resolved", { selector: "dt" })).toBeInTheDocument();
  });

  it("shows a dismissed case with no violation", () => {
    renderSection({
      reports: [
        report({ status: "dismissed", resolvedAt: "2026-12-06T08:30:00.000Z" }),
      ],
    });

    expect(screen.getByText("Closed")).toBeInTheDocument();
    expect(
      screen.getByText("We reviewed your report and found no violation."),
    ).toBeInTheDocument();
  });

  it("points an empty section back to filing from a conversation", () => {
    renderSection({ reports: [] });

    expect(
      screen.getByText("No reports yet. You can report a message from a conversation."),
    ).toBeInTheDocument();
  });

  it("renders the section's own retry when the read fails", () => {
    renderSection({ reports: [], loadFailed: true });

    expect(screen.getByText("Your reports could not load.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("keeps the last loaded rows visible with a stale notice while offline", () => {
    Object.defineProperty(navigator, "onLine", { configurable: true, value: false });

    renderSection();

    expect(screen.getByText("You're offline")).toBeInTheDocument();
    expect(screen.getByText("Showing the reports from your last visit."))
      .toBeInTheDocument();
    expect(screen.getByText("Harassment")).toBeInTheDocument();
  });
});
