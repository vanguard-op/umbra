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

import { ActionLogView } from "../../../app/(owner)/activity/action-log-view";
import { STATUS_QUERY, actionRowFor } from "../../../app/(owner)/activity/format";
import { actionRecord, actionVersion } from "../activity-fixtures";

function editedAction(id: string, description: string, createdHour = 10) {
  return actionRecord({
    id,
    description,
    costCents: 1_200,
    executedAt: `2026-12-06T${String(createdHour).padStart(2, "0")}:00:00.000Z`,
    versions: [
      actionVersion({
        versionNumber: 1,
        source: "proposed",
        description,
        costCents: 1_200,
      }),
      actionVersion({
        versionNumber: 2,
        source: "approved",
        description: `${description} (approved)`,
        costCents: 1_800,
        createdAt: "2026-12-06T09:05:00.000Z",
      }),
    ],
  });
}

function renderView(
  overrides: Partial<ComponentProps<typeof ActionLogView>> = {},
) {
  return render(
    <ActionLogView
      latest={null}
      rows={[]}
      statusFilter="all"
      category={null}
      sort="newest"
      range={{ preset: "all", from: null, to: null }}
      q=""
      locale="en-US"
      cursor={null}
      nextCursor={null}
      loadError={false}
      empty
      noMatch={false}
      {...overrides}
    />,
  );
}

describe("Action Log edited marker and purchase status (Screen 15, FEAT-008)", () => {
  it("marks the edited action in both the feature block and its row", () => {
    const latest = actionRowFor(
      editedAction("action-latest", "Book the corner table for four."),
      "en-US",
      "Etc/UTC",
    );
    const row = actionRowFor(
      editedAction("action-row", "Send the revised itinerary to Ravi.", 9),
      "en-US",
      "Etc/UTC",
    );

    renderView({ latest, rows: [row], empty: false });

    expect(screen.getAllByText("Edited")).toHaveLength(2);
    expect(latest.href).toBe("/activity/action-latest");
    expect(row.href).toBe("/activity/action-row");
  });

  it("keeps an unedited action free of the marker", () => {
    const latest = actionRowFor(
      actionRecord({ id: "action-plain", description: "Send the itinerary." }),
      "en-US",
      "Etc/UTC",
    );

    renderView({ latest, rows: [], empty: false });

    expect(screen.queryByText("Edited")).not.toBeInTheDocument();
  });

  it("shows an authenticating purchase and files it under the waiting filter", () => {
    const latest = actionRowFor(
      actionRecord({
        id: "action-auth",
        description: "Pay for the tasting menu.",
        status: "authenticating",
        reversible: false,
        executedAt: undefined,
      }),
      "en-US",
      "Etc/UTC",
    );

    renderView({ latest, rows: [], empty: false });

    expect(screen.getAllByText("Authenticating").length).toBeGreaterThan(0);
    expect(STATUS_QUERY.waiting).toContain("authenticating");

    const statusGroup = screen.getByRole("group", { name: "Filter by status" });
    expect(within(statusGroup).getByRole("link", { name: "Waiting" })).toHaveAttribute(
      "href",
      "/activity?status=waiting",
    );
  });
});
