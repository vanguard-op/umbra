import { beforeEach, describe, expect, it, vi } from "vitest";

import { previewShadow, saveShadow } from "../../app/(onboarding)/onboarding/shadow/actions";

const mocks = vi.hoisted(() => ({
  call: vi.fn(),
  getSessionApi: vi.fn(),
  revalidatePath: vi.fn(),
}));

vi.mock("../../lib/api/server", () => ({
  getSessionApi: mocks.getSessionApi,
}));

vi.mock("next/cache", () => ({
  revalidatePath: mocks.revalidatePath,
}));

describe("Shadow Introduction actions (FEAT-002/013, Screen 5)", () => {
  beforeEach(() => {
    mocks.call.mockReset();
    mocks.getSessionApi.mockReset();
    mocks.revalidatePath.mockReset();
    mocks.getSessionApi.mockResolvedValue({
      client: { call: mocks.call },
      session: {},
    });
  });

  it("saves the shadow name and tone, then opens Home", async () => {
    mocks.call.mockResolvedValue({ ok: true, data: {} });

    const outcome = await saveShadow({ name: "  Morrow  ", tone: "warm" });

    expect(mocks.call).toHaveBeenCalledWith("updateCurrentShadow", {
      body: { name: "Morrow", tone: "warm" },
    });
    expect(mocks.revalidatePath).toHaveBeenCalledWith("/onboarding/shadow");
    expect(outcome).toEqual({ ok: true, destination: "/home" });
  });

  it("validates the name and tone before writing", async () => {
    await expect(saveShadow({ name: "   ", tone: "plain" })).resolves.toEqual({
      ok: false,
      code: "validation",
    });
    await expect(saveShadow({ name: "a".repeat(41), tone: "plain" })).resolves.toEqual({
      ok: false,
      code: "validation",
    });
    await expect(saveShadow({ name: "Morrow", tone: "loud" })).resolves.toEqual({
      ok: false,
      code: "validation",
    });
    expect(mocks.call).not.toHaveBeenCalled();
  });

  it("returns the generated preview for the chosen tone", async () => {
    mocks.call.mockResolvedValue({
      ok: true,
      data: { text: "Dana will reply by Thursday.", generated: true },
    });

    await expect(previewShadow("plain")).resolves.toEqual({
      ok: true,
      text: "Dana will reply by Thursday.",
      generated: true,
    });
  });

  it("maps a model outage to the static-sample state", async () => {
    mocks.call.mockResolvedValue({
      ok: false,
      failure: { code: "unavailable", status: 503 },
    });

    await expect(previewShadow("warm")).resolves.toEqual({
      ok: false,
      code: "unavailable",
    });
  });

  it("refuses to preview or save without a session", async () => {
    mocks.getSessionApi.mockResolvedValue(null);

    await expect(saveShadow({ name: "Morrow", tone: "plain" })).resolves.toEqual({
      ok: false,
      code: "unauthenticated",
    });
    await expect(previewShadow("plain")).resolves.toEqual({
      ok: false,
      code: "unauthenticated",
    });
    expect(mocks.call).not.toHaveBeenCalled();
  });
});
