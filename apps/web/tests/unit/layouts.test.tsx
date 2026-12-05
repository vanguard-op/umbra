import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const navigation = vi.hoisted(() => {
  class RedirectSignal extends Error {
    readonly destination: string;

    constructor(destination: string) {
      super(destination);
      this.destination = destination;
    }
  }

  return {
    RedirectSignal,
    redirect: vi.fn((destination: string): never => {
      throw new RedirectSignal(destination);
    }),
  };
});

const getSessionApi = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  redirect: navigation.redirect,
  usePathname: () => "/home",
}));

vi.mock("../../lib/api/server", () => ({ getSessionApi }));

import ConsentLayout from "../../app/(consent)/layout";
import OwnerLayout from "../../app/(owner)/layout";

const USER = {
  id: "user-1",
  displayName: "Dana Whitfield",
  email: "dana@example.com",
  locale: "en-US" as const,
  role: "user" as const,
  ageAttestedAt: "2025-11-01T00:00:00.000Z",
  status: "active" as const,
  createdAt: "2025-11-01T00:00:00.000Z",
};

function signedIn(call: ReturnType<typeof vi.fn>): void {
  getSessionApi.mockResolvedValue({
    client: { call },
    session: {
      accessToken: "access-token",
      refreshToken: "refresh-token",
      accessTokenExpiresAt: "2026-12-05T01:00:00.000Z",
      refreshTokenExpiresAt: "2027-01-04T00:00:00.000Z",
    },
  });
}

beforeEach(() => {
  navigation.redirect.mockClear();
  getSessionApi.mockReset();
});

describe("OwnerLayout", () => {
  it("sends a request without a usable session to Welcome", async () => {
    getSessionApi.mockResolvedValue(null);

    await expect(OwnerLayout({ children: <h1>Home</h1> })).rejects.toBeInstanceOf(
      navigation.RedirectSignal,
    );
    expect(navigation.redirect).toHaveBeenCalledWith("/welcome");
  });

  it("renders the owner shell with the projected name and navigation", async () => {
    const call = vi.fn().mockResolvedValue({ ok: true, data: USER });
    signedIn(call);

    render(await OwnerLayout({ children: <h1>Home</h1> }));

    expect(call).toHaveBeenCalledWith("getCurrentUser");
    expect(screen.getByText("Dana Whitfield")).toBeVisible();
    expect(screen.getByRole("main")).toHaveTextContent("Home");
    expect(screen.getAllByRole("link", { name: "Home" }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: "Settings" }).length).toBeGreaterThan(0);
  });

  it("keeps the shell when the projection is rejected instead of looping through Welcome", async () => {
    const call = vi.fn().mockResolvedValue({
      ok: false,
      failure: { code: "unauthenticated", status: 401 },
    });
    signedIn(call);

    render(await OwnerLayout({ children: <h1>Home</h1> }));

    expect(navigation.redirect).not.toHaveBeenCalled();
    expect(screen.getByText("Signed in as")).toBeVisible();
    expect(screen.getByRole("main")).toHaveTextContent("Home");
    expect(screen.queryByText("Dana Whitfield")).toBeNull();
  });

  it("keeps the shell during a gateway outage instead of redirecting", async () => {
    const call = vi.fn().mockResolvedValue({
      ok: false,
      failure: { code: "network", status: 0 },
    });
    signedIn(call);

    render(await OwnerLayout({ children: <h1>Home</h1> }));

    expect(navigation.redirect).not.toHaveBeenCalled();
    expect(screen.getByText("Signed in as")).toBeVisible();
    expect(screen.getByRole("main")).toHaveTextContent("Home");
    expect(screen.queryByText("Dana Whitfield")).toBeNull();
  });

  it("does not render an admin route", async () => {
    const call = vi.fn().mockResolvedValue({ ok: true, data: USER });
    signedIn(call);

    render(await OwnerLayout({ children: <h1>Home</h1> }));

    const links = screen.getAllByRole("link").map((link) => link.getAttribute("href"));
    expect(links.some((href) => href?.startsWith("/admin"))).toBe(false);
  });
});

describe("ConsentLayout", () => {
  it("renders minimal chrome for a signed-out recipient without reading a session", () => {
    render(ConsentLayout({ children: <h1>Join Dana</h1> }));

    expect(getSessionApi).not.toHaveBeenCalled();
    expect(navigation.redirect).not.toHaveBeenCalled();
    expect(screen.getByRole("main")).toHaveTextContent("Join Dana");
    expect(screen.queryByRole("link", { name: "Conversations" })).toBeNull();
    expect(screen.getByRole("link", { name: "Umbra" })).toHaveAttribute("href", "/welcome");
  });
});
