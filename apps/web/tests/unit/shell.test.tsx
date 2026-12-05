import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  usePathname: () => "/threads/thread-1",
}));

import { ConsentShell } from "../../components/shell/consent-shell";
import { OwnerShell } from "../../components/shell/owner-shell";

describe("OwnerShell", () => {
  it("provides the owner navigation, the signed-in name, and a main landmark", () => {
    render(
      <OwnerShell displayName="Dana Whitfield">
        <h1>Thread</h1>
      </OwnerShell>,
    );

    expect(screen.getByRole("link", { name: "Skip to content" })).toBeInTheDocument();
    expect(screen.getByRole("main")).toHaveTextContent("Thread");
    expect(screen.getByText("Dana Whitfield")).toBeVisible();
    expect(screen.getAllByRole("link", { name: "Home" }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: "Conversations" }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: "Friends" }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: "Settings" }).length).toBeGreaterThan(0);
  });

  it("marks the active destination without replacing the document heading", () => {
    render(
      <OwnerShell displayName="Dana Whitfield">
        <h1>Thread</h1>
      </OwnerShell>,
    );

    const active = screen
      .getAllByRole("link", { name: "Conversations" })
      .filter((link) => link.getAttribute("aria-current") === "page");
    expect(active.length).toBeGreaterThan(0);
    expect(screen.getByRole("heading", { level: 1, name: "Thread" })).toBeVisible();
  });

  it("pins the side rail to the viewport so a long thread cannot scroll it away", () => {
    render(
      <OwnerShell displayName="Dana Whitfield">
        <h1>Thread</h1>
      </OwnerShell>,
    );

    // Screen 8: the rail stays reachable at tablet and desktop widths while the thread scrolls.
    const rail = screen.getByRole("complementary");
    expect(rail).toHaveClass("tablet:sticky");
    expect(rail).toHaveClass("tablet:top-0");
    expect(rail).toHaveClass("tablet:h-svh");
    expect(rail).toHaveClass("hidden");
  });

  it("does not render an admin route", () => {
    render(
      <OwnerShell displayName="Dana Whitfield">
        <h1>Home</h1>
      </OwnerShell>,
    );

    const links = screen.getAllByRole("link").map((link) => link.getAttribute("href"));
    expect(links.some((href) => href?.startsWith("/admin"))).toBe(false);
  });
});

describe("ConsentShell", () => {
  it("renders minimal chrome without the owner navigation", () => {
    render(
      <ConsentShell>
        <h1>Join Dana</h1>
      </ConsentShell>,
    );

    expect(screen.getByRole("main")).toHaveTextContent("Join Dana");
    expect(screen.queryByRole("link", { name: "Conversations" })).toBeNull();
    expect(screen.getByRole("link", { name: "Umbra" })).toHaveAttribute("href", "/welcome");
  });
});
