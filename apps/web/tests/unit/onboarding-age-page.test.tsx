import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import AgePage from "../../app/(public)/age/page";

const mocks = vi.hoisted(() => ({
  call: vi.fn(),
  getSessionApi: vi.fn(),
  redirect: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  redirect: mocks.redirect,
  useRouter: () => ({ push: vi.fn(), refresh: vi.fn() }),
}));

vi.mock("../../lib/api/server", () => ({
  getSessionApi: mocks.getSessionApi,
}));

vi.mock("../../app/(public)/flow-header", () => ({
  FlowHeader: () => null,
}));

describe("Screen 2: Age Attestation entry gate", () => {
  beforeEach(() => {
    mocks.call.mockReset();
    mocks.getSessionApi.mockReset();
    mocks.redirect.mockReset();
    mocks.redirect.mockImplementation((destination: string) => {
      throw new Error(`redirect:${destination}`);
    });
  });

  it("sends an active account Home instead of showing the pending copy", async () => {
    mocks.getSessionApi.mockResolvedValue({ client: { call: mocks.call }, session: {} });
    mocks.call.mockResolvedValue({ ok: true, data: { status: "active" } });

    await expect(AgePage()).rejects.toThrow("redirect:/home");
  });

  it("lets a pending account open the screen and finish its attestation", async () => {
    mocks.getSessionApi.mockResolvedValue({ client: { call: mocks.call }, session: {} });
    mocks.call.mockResolvedValue({ ok: true, data: { status: "pending" } });

    render(await AgePage());

    expect(
      screen.getByRole("heading", { level: 1, name: "Finish confirming your age" }),
    ).toBeVisible();
    expect(mocks.redirect).not.toHaveBeenCalled();
  });

  it("keeps the public entry copy for a signed-out visitor", async () => {
    mocks.getSessionApi.mockResolvedValue(null);

    render(await AgePage());

    expect(
      screen.getByRole("heading", { level: 1, name: "A quick check before we start" }),
    ).toBeVisible();
    expect(mocks.call).not.toHaveBeenCalled();
  });

  it("sends a signed-in account inward when its status cannot be read", async () => {
    mocks.getSessionApi.mockResolvedValue({ client: { call: mocks.call }, session: {} });
    mocks.call.mockResolvedValue({ ok: false, failure: { code: "network", status: 0 } });

    await expect(AgePage()).rejects.toThrow("redirect:/home");
  });
});
