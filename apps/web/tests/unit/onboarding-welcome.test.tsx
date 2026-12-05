import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import WelcomePage from "../../app/(public)/welcome/page";

function page(search: Record<string, string> = {}) {
  return WelcomePage({ searchParams: Promise.resolve(search) });
}

describe("Screen 1: Welcome", () => {
  it("leads with the mark and the one-line promise, then the two entry actions", async () => {
    render(await page());

    expect(
      screen.getByRole("heading", { level: 1, name: "Your shadow, in the room." }),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "Create an account" })).toHaveAttribute(
      "href",
      "/age",
    );
    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute(
      "href",
      "/sign-up?mode=sign-in",
    );
    expect(
      screen.getByText(/Every friend sees that it's an agent/),
    ).toBeVisible();
  });

  it("keeps a safe deep-link target on the sign-in entry", async () => {
    render(await page({ next: "/threads/thread-1?tab=summary" }));

    expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute(
      "href",
      "/sign-up?mode=sign-in&next=%2Fthreads%2Fthread-1%3Ftab%3Dsummary",
    );
    expect(screen.getByText(/take you back to where you were/)).toBeVisible();
  });

  it("shows the declared error when a deep link cannot resolve", async () => {
    render(await page({ next: "https://example.com/elsewhere" }));

    expect(screen.getByRole("alert")).toHaveTextContent("That link went nowhere");
    expect(screen.getByRole("link", { name: "Start from Welcome" })).toHaveAttribute(
      "href",
      "/welcome",
    );
  });

  it("shows the age-floor notice Welcome receives from the age gate", async () => {
    render(await page({ ageFloor: "1" }));

    expect(screen.getByText("Umbra is for adults")).toBeVisible();
    expect(screen.getByText(/Nothing has been saved/)).toBeVisible();
  });
});
