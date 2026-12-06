import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AuditView } from "../../components/audit/audit-view";
import {
  DEFAULT_AUDIT_FILTERS,
  type AuditFiltersState,
} from "../../components/audit/params";
import { auditEvent, REPORT_ID } from "./fixtures";

const exportAction = vi.fn();

function renderAudit(
  options: Readonly<{
    events?: ReturnType<typeof auditEvent>[];
    filters?: AuditFiltersState;
    nextCursor?: string | null;
    canExport?: boolean;
  }> = {},
) {
  return render(
    <AuditView
      events={options.events ?? [auditEvent()]}
      filters={options.filters ?? DEFAULT_AUDIT_FILTERS}
      nextCursor={options.nextCursor ?? null}
      canExport={options.canExport ?? true}
      exportAction={exportAction}
    />,
  );
}

describe("audit log view (Screen 22)", () => {
  beforeEach(() => {
    exportAction.mockReset();
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("gives the most recent enforcement action the list and links its report", () => {
    renderAudit({
      events: [
        auditEvent({
          actorRole: "trust_safety_lead",
          targetType: "report",
          targetId: REPORT_ID,
        }),
        auditEvent({
          id: "audit-2",
          actorRole: "support",
          action: "read_case",
          targetType: "message",
          targetId: "message-1",
          createdAt: "2026-12-05T09:00:00.000Z",
        }),
      ],
    });

    expect(
      screen.getByRole("heading", { name: "Suspend shadow" }),
    ).toBeInTheDocument();
    expect(
      screen.getAllByText("The shadow encouraged self-harm.").length,
    ).toBeGreaterThan(0);
    expect(screen.getByRole("link", { name: /Open report/ })).toHaveAttribute(
      "href",
      `/admin/reports/${REPORT_ID}`,
    );
    expect(screen.getByText("Other entries")).toBeInTheDocument();
    expect(screen.getByText("Read case")).toBeInTheDocument();
  });

  it("shows the declared empty and no-match states", () => {
    renderAudit({ events: [] });
    expect(screen.getByText("No audit entries yet")).toBeInTheDocument();

    renderAudit({
      events: [],
      filters: { ...DEFAULT_AUDIT_FILTERS, actorRole: "support" },
    });
    expect(screen.getByText("No entries match these filters")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Clear filters" })).toHaveAttribute(
      "href",
      "/admin/audit",
    );
  });

  it("states the Support export boundary instead of rendering a disabled control", () => {
    renderAudit({ canExport: false });

    expect(screen.queryByRole("button", { name: "Export log" })).not.toBeInTheDocument();
    expect(
      screen.getByText("Audit export needs a Trust & Safety role."),
    ).toBeInTheDocument();
  });

  it("surfaces the server's truncated flag for a large export", async () => {
    exportAction.mockResolvedValue({
      ok: true,
      data: {
        items: [auditEvent()],
        truncated: true,
        generatedAt: "2026-12-05T12:00:00.000Z",
      },
    });
    renderAudit({
      filters: { ...DEFAULT_AUDIT_FILTERS, from: "2026-12-01", to: "2026-12-05" },
    });

    fireEvent.click(screen.getByRole("button", { name: "Export log" }));

    expect(
      await screen.findByText("Export limited to 10,000 entries"),
    ).toBeInTheDocument();
    expect(exportAction).toHaveBeenCalledWith({
      from: "2026-12-01T00:00:00.000Z",
      to: "2026-12-05T23:59:59.999Z",
    });
  });

  it("renders an audit-store outage when the export is blocked", async () => {
    exportAction.mockResolvedValue({ ok: false, code: "unavailable" });
    renderAudit();

    fireEvent.click(screen.getByRole("button", { name: "Export log" }));

    expect(await screen.findByText(/audit store is unavailable/i)).toBeInTheDocument();
  });

  it("offers a cursor link that keeps the filters", () => {
    renderAudit({
      filters: { ...DEFAULT_AUDIT_FILTERS, actorRole: "trust_safety" },
      nextCursor: "cursor-2",
    });

    expect(
      screen.getByRole("link", { name: "Load older entries" }),
    ).toHaveAttribute("href", "/admin/audit?actorRole=trust_safety&cursor=cursor-2");
  });

  it("waits for the export result before showing the ready state", async () => {
    let settle: (value: unknown) => void = () => undefined;
    exportAction.mockReturnValue(
      new Promise((resolve) => {
        settle = resolve;
      }),
    );
    renderAudit();

    fireEvent.click(screen.getByRole("button", { name: "Export log" }));
    expect(
      screen.getByRole("button", { name: "Preparing export…" }),
    ).toBeDisabled();

    settle({
      ok: true,
      data: {
        items: [auditEvent()],
        truncated: false,
        generatedAt: "2026-12-05T12:00:00.000Z",
      },
    });
    await waitFor(() =>
      expect(screen.getByText("Export ready")).toBeInTheDocument(),
    );
  });
});
