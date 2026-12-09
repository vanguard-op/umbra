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

const row = actionRowFor(
  actionRecord({
    id: "action-row",
    description: "Send the revised itinerary to Ravi.",
    status: "failed",
  }),
  "en-US",
  "Etc/UTC",
);

function renderView(
  overrides: Partial<ComponentProps<typeof ActionLogView>> = {},
) {
  return render(
    <ActionLogView
      latest={null}
      rows={[row]}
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

function hiddenValue(form: HTMLFormElement, name: string): string | null {
  return form.querySelector<HTMLInputElement>(`input[type="hidden"][name="${name}"]`)
    ?.value ?? null;
}

describe("Action Log date range filter (Screen 15, FEAT-008)", () => {
  it("offers today, the last 7 days, the last 30 days, all time, and a custom range", () => {
    renderView();

    const group = screen.getByRole("group", { name: "Filter by date" });
    expect(within(group).getByRole("link", { name: "All time" })).toHaveAttribute(
      "href",
      "/activity",
    );
    expect(within(group).getByRole("link", { name: "Today" })).toHaveAttribute(
      "href",
      "/activity?range=today",
    );
    expect(within(group).getByRole("link", { name: "Last 7 days" })).toHaveAttribute(
      "href",
      "/activity?range=7d",
    );
    expect(within(group).getByRole("link", { name: "Last 30 days" })).toHaveAttribute(
      "href",
      "/activity?range=30d",
    );
    expect(within(group).getByRole("link", { name: "Custom" })).toHaveAttribute(
      "href",
      "/activity?range=custom",
    );
  });

  it("combines the range with the status and category filters in one URL", () => {
    renderView({ statusFilter: "failed", category: "purchase" });

    const group = screen.getByRole("group", { name: "Filter by date" });
    expect(within(group).getByRole("link", { name: "Last 7 days" })).toHaveAttribute(
      "href",
      "/activity?status=failed&category=purchase&range=7d",
    );

    const statusGroup = screen.getByRole("group", { name: "Filter by status" });
    expect(within(statusGroup).getByRole("link", { name: "Executed" })).toHaveAttribute(
      "href",
      "/activity?status=executed&category=purchase",
    );
  });

  it("holds a custom start and end date in the URL and in the form", () => {
    renderView({
      statusFilter: "failed",
      category: "purchase",
      range: { preset: "custom", from: "2026-12-01", to: "2026-12-06" },
    });

    const start = screen.getByLabelText("Start date");
    const end = screen.getByLabelText("End date");
    expect(start).toHaveValue("2026-12-01");
    expect(end).toHaveValue("2026-12-06");
    expect(start).toHaveAttribute("name", "from");
    expect(end).toHaveAttribute("name", "to");

    const form = start.closest("form");
    expect(form).not.toBeNull();
    if (form === null) return;
    expect(within(form).getByRole("button", { name: "Apply dates" })).toBeInTheDocument();
    expect(hiddenValue(form, "range")).toBe("custom");
    expect(hiddenValue(form, "status")).toBe("failed");
    expect(hiddenValue(form, "category")).toBe("purchase");

    // The custom link keeps the dates the owner already chose.
    const group = screen.getByRole("group", { name: "Filter by date" });
    expect(within(group).getByRole("link", { name: "Custom" })).toHaveAttribute(
      "href",
      "/activity?status=failed&category=purchase&range=custom&from=2026-12-01&to=2026-12-06",
    );
    expect(within(group).getByRole("link", { name: "Custom" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("carries the range into the search form and the paging links", () => {
    renderView({
      range: { preset: "7d", from: null, to: null },
      q: "taxi",
      cursor: "cursor-1",
      nextCursor: "cursor-2",
    });

    const searchForm = screen.getByLabelText("Search actions").closest("form");
    expect(searchForm).not.toBeNull();
    if (searchForm === null) return;
    expect(hiddenValue(searchForm, "range")).toBe("7d");
    // The search field is the only control that submits q, so a new search replaces the old one.
    expect(searchForm.querySelectorAll('input[name="q"]')).toHaveLength(1);
    expect(screen.getByLabelText("Search actions")).toHaveValue("taxi");

    const datesForm = screen.getByLabelText("Start date").closest("form");
    expect(datesForm).not.toBeNull();
    if (datesForm === null) return;
    expect(hiddenValue(datesForm, "q")).toBe("taxi");

    expect(screen.getByRole("link", { name: "Next page" })).toHaveAttribute(
      "href",
      "/activity?range=7d&q=taxi&cursor=cursor-2",
    );
    expect(screen.getByRole("link", { name: "Back to newest" })).toHaveAttribute(
      "href",
      "/activity?range=7d&q=taxi",
    );
  });

  it("keeps a chosen custom range selected before a date is entered", () => {
    renderView({ range: { preset: "custom", from: null, to: null } });

    const group = screen.getByRole("group", { name: "Filter by date" });
    expect(within(group).getByRole("link", { name: "Custom" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(within(group).getByRole("link", { name: "All time" })).not.toHaveAttribute(
      "aria-current",
    );
    expect(screen.getByLabelText("Start date")).toHaveValue("");
    expect(screen.getByLabelText("End date")).toHaveValue("");
  });

  it("names the applied range when it excludes every action", () => {
    renderView({
      rows: [],
      range: { preset: "7d", from: null, to: null },
      noMatch: true,
    });

    expect(
      screen.getByRole("heading", { name: "No actions match these filters." }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "No actions were recorded in the last 7 days. Try a wider range, or clear the filters.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Clear filters" })).toHaveAttribute(
      "href",
      "/activity",
    );
  });

  it("names both custom dates when a custom range matches nothing", () => {
    renderView({
      rows: [],
      range: { preset: "custom", from: "2026-12-01", to: "2026-12-06" },
      noMatch: true,
    });

    expect(
      screen.getByText(
        "No actions were recorded between Dec 1, 2026 and Dec 6, 2026. Try a wider range, or clear the filters.",
      ),
    ).toBeInTheDocument();
  });
});
