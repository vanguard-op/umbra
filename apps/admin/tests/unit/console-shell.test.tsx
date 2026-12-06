import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ConsoleShell } from "../../components/console/console-shell";

const pathname = vi.hoisted(() => ({ current: "/admin" }));

vi.mock("next/navigation", () => ({
  usePathname: () => pathname.current,
}));

const signOut = vi.fn(async () => undefined);

describe("console shell (Screens 20-22)", () => {
  it("states a Support reader's boundary once and keeps the nav quiet", () => {
    pathname.current = "/admin";
    render(
      <ConsoleShell
        displayName="Rae"
        role="support"
        capabilities={["read_case"]}
        signOut={signOut}
      >
        <p>Case queue</p>
      </ConsoleShell>,
    );

    expect(screen.getByRole("link", { name: "Skip to content" })).toHaveAttribute(
      "href",
      "#main",
    );
    expect(screen.getByRole("link", { name: "Cases" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(screen.getByText(/Support access/)).toHaveTextContent(
      "need a Trust & Safety role",
    );
    expect(screen.getByText("Case queue")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument();
  });

  it("tells an enforcer that decisions are audited", () => {
    pathname.current = "/admin/reports/report-1";
    render(
      <ConsoleShell
        displayName="Priya"
        role="trust_safety_lead"
        capabilities={["read_case", "resolve_case", "decide_hold"]}
        signOut={signOut}
      >
        <p>Case queue</p>
      </ConsoleShell>,
    );

    expect(screen.getByText(/Every decision is audited/)).toBeInTheDocument();
    expect(screen.getByText("Priya")).toBeInTheDocument();
    expect(screen.getByText("Trust & Safety Lead")).toBeInTheDocument();
  });

  it("shows Audit to every role that can read the log", () => {
    pathname.current = "/admin/audit";
    render(
      <ConsoleShell
        displayName="Rae"
        role="support"
        capabilities={["read_case"]}
        signOut={signOut}
      >
        <p>Audit log</p>
      </ConsoleShell>,
    );

    expect(screen.getByRole("link", { name: "Audit" })).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(screen.getByRole("link", { name: "Cases" })).not.toHaveAttribute(
      "aria-current",
    );
  });

  it("omits Audit when the capability set cannot read it", () => {
    pathname.current = "/admin";
    render(
      <ConsoleShell
        displayName="Rae"
        role="support"
        capabilities={[]}
        signOut={signOut}
      >
        <p>Case queue</p>
      </ConsoleShell>,
    );

    expect(screen.queryByRole("link", { name: "Audit" })).not.toBeInTheDocument();
  });

  it("keeps the rail destinations named and the workspace dated", () => {
    pathname.current = "/admin";
    render(
      <ConsoleShell
        displayName="Priya Raman"
        role="trust_safety_lead"
        capabilities={["read_case", "resolve_case", "decide_hold"]}
        signOut={signOut}
      >
        <p>Case queue</p>
      </ConsoleShell>,
    );

    const cases = screen.getByRole("link", { name: "Cases" });
    expect(cases).toHaveAttribute("aria-label", "Cases");
    expect(cases).toHaveAttribute("title", "Cases");
    expect(screen.getByRole("link", { name: "Case desk" })).toHaveAttribute(
      "href",
      "/admin",
    );
    expect(screen.getByText("All times UTC")).toBeInTheDocument();
    expect(screen.getByText("PR")).toBeInTheDocument();
  });
});
