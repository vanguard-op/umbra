import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import WelcomePage from "../../app/(public)/welcome/page";

describe("Welcome screen (Screen 1)", () => {
  it("puts the mark, promise, and the two entry actions in the first view", async () => {
    render(await WelcomePage({ searchParams: Promise.resolve({}) }));

    expect(
      screen.getByRole("heading", { level: 1, name: "Your shadow, in the room." }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Create an account" })).toHaveAttribute(
      "href",
      "/age",
    );
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute(
      "href",
      "/sign-up?mode=sign-in",
    );
    expect(
      screen.getByText(/Your shadow can't contact anyone without your say-so/),
    ).toBeInTheDocument();
  });

  it("carries a safe return path into both entry actions", async () => {
    render(
      await WelcomePage({
        searchParams: Promise.resolve({ next: "/invite/token-1" }),
      }),
    );

    expect(screen.getByRole("link", { name: "Create an account" })).toHaveAttribute(
      "href",
      `/age?next=${encodeURIComponent("/invite/token-1")}`,
    );
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute(
      "href",
      `/sign-up?mode=sign-in&next=${encodeURIComponent("/invite/token-1")}`,
    );
    expect(screen.getByText(/take you back to where you were/)).toBeInTheDocument();
  });

  it("shows the deep-link error state and a way back to Welcome", async () => {
    render(
      await WelcomePage({
        searchParams: Promise.resolve({ next: "https://evil.test" }),
      }),
    );

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("That link went nowhere");
    expect(screen.getByRole("link", { name: "Start from Welcome" })).toHaveAttribute(
      "href",
      "/welcome",
    );
  });

  it("explains the age floor after a false attestation", async () => {
    render(
      await WelcomePage({
        searchParams: Promise.resolve({ under_age: "1" }),
      }),
    );

    expect(screen.getByText("Umbra is for adults")).toBeInTheDocument();
    expect(screen.getByText(/Nothing has been saved/)).toBeInTheDocument();
  });
});
