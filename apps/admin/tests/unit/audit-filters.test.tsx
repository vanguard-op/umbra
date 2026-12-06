import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AuditFilters } from "../../components/audit/audit-filters";
import {
  auditHref,
  auditQueryFromFilters,
  DEFAULT_AUDIT_FILTERS,
  parseAuditFilters,
} from "../../components/audit/params";

const push = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push }),
}));

describe("audit filters (Screen 22)", () => {
  beforeEach(() => {
    push.mockReset();
  });

  it("writes actor role and target type to the URL as they change", () => {
    render(<AuditFilters filters={DEFAULT_AUDIT_FILTERS} />);

    fireEvent.change(screen.getByLabelText("Actor role"), {
      target: { value: "trust_safety" },
    });
    expect(push).toHaveBeenLastCalledWith("/admin/audit?actorRole=trust_safety");

    fireEvent.change(screen.getByLabelText("Target type"), {
      target: { value: "report" },
    });
    expect(push).toHaveBeenLastCalledWith(
      "/admin/audit?actorRole=trust_safety&targetType=report",
    );
  });

  it("applies an action name and inclusive date range on submit", () => {
    render(<AuditFilters filters={DEFAULT_AUDIT_FILTERS} />);

    fireEvent.change(screen.getByLabelText("Action"), {
      target: { value: "suspend_shadow" },
    });
    fireEvent.change(screen.getByLabelText("From"), {
      target: { value: "2026-12-01" },
    });
    fireEvent.change(screen.getByLabelText("To"), {
      target: { value: "2026-12-05" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Apply filters" }));

    expect(push).toHaveBeenLastCalledWith(
      "/admin/audit?action=suspend_shadow&from=2026-12-01&to=2026-12-05",
    );
  });

  it("clears every filter back to the unfiltered audit route", () => {
    render(
      <AuditFilters
        filters={{ ...DEFAULT_AUDIT_FILTERS, actorRole: "support" }}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
    expect(push).toHaveBeenLastCalledWith("/admin/audit");
  });

  it("rejects unknown filter values and converts dates to inclusive UTC instants", () => {
    expect(
      parseAuditFilters({
        actorRole: "owner",
        action: "  suspend_shadow  ",
        targetType: "report",
        from: "2026-12-01",
        to: "not-a-date",
      }),
    ).toEqual({
      actorRole: "all",
      action: "suspend_shadow",
      targetType: "report",
      from: "2026-12-01",
      to: "",
    });

    expect(
      auditQueryFromFilters({
        actorRole: "trust_safety_lead",
        action: "warn_user",
        targetType: "user",
        from: "2026-12-01",
        to: "2026-12-05",
      }),
    ).toEqual({
      actorRole: "trust_safety_lead",
      action: "warn_user",
      targetType: "user",
      from: "2026-12-01T00:00:00.000Z",
      to: "2026-12-05T23:59:59.999Z",
    });
  });

  it("keeps a cursor while replacing filters", () => {
    expect(auditHref(DEFAULT_AUDIT_FILTERS, "cursor-2")).toBe(
      "/admin/audit?cursor=cursor-2",
    );
  });
});
