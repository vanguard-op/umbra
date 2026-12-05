import { beforeEach, describe, expect, it, vi } from "vitest";

import { saveProfile } from "../../app/(onboarding)/onboarding/profile/actions";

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

function profileBody(overrides: Record<string, string> = {}): FormData {
  const body = new FormData();
  body.set("displayName", overrides.displayName ?? "Dana Whitfield");
  body.set("locale", overrides.locale ?? "en-US");
  body.set("timeZone", overrides.timeZone ?? "Etc/UTC");
  return body;
}

describe("Profile Setup actions (FEAT-001, EVT-004, NFR-038)", () => {
  beforeEach(() => {
    mocks.call.mockReset();
    mocks.getSessionApi.mockReset();
    mocks.revalidatePath.mockReset();
    mocks.getSessionApi.mockResolvedValue({
      client: { call: mocks.call },
      session: {},
    });
  });

  it("saves the text profile and advances to Shadow Introduction", async () => {
    mocks.call.mockResolvedValue({ ok: true, data: {} });

    const outcome = await saveProfile(profileBody());

    expect(mocks.call).toHaveBeenCalledWith("updateCurrentUser", {
      body: { displayName: "Dana Whitfield", locale: "en-US", timeZone: "Etc/UTC" },
    });
    expect(mocks.revalidatePath).toHaveBeenCalledWith("/onboarding/profile");
    expect(outcome).toEqual({ ok: true, destination: "/onboarding/shadow" });
  });

  it("submits the chosen IANA time zone", async () => {
    mocks.call.mockResolvedValue({ ok: true, data: {} });

    await saveProfile(profileBody({ timeZone: "Europe/Berlin" }));

    expect(mocks.call).toHaveBeenCalledWith("updateCurrentUser", {
      body: { displayName: "Dana Whitfield", locale: "en-US", timeZone: "Europe/Berlin" },
    });
  });

  it("falls back to Etc/UTC when the form omits the time zone", async () => {
    mocks.call.mockResolvedValue({ ok: true, data: {} });
    const body = profileBody();
    body.delete("timeZone");

    await saveProfile(body);

    expect(mocks.call).toHaveBeenCalledWith("updateCurrentUser", {
      body: { displayName: "Dana Whitfield", locale: "en-US", timeZone: "Etc/UTC" },
    });
  });

  it("rejects an empty or overlong name, an unsupported locale, and an invalid time zone before writing", async () => {
    await expect(saveProfile(profileBody({ displayName: "   " }))).resolves.toEqual({
      ok: false,
      code: "validation",
    });
    await expect(
      saveProfile(profileBody({ displayName: "a".repeat(81) })),
    ).resolves.toEqual({ ok: false, code: "validation" });
    await expect(saveProfile(profileBody({ locale: "fr-FR" }))).resolves.toEqual({
      ok: false,
      code: "validation",
    });
    await expect(saveProfile(profileBody({ timeZone: "Mars/Olympus_Mons" }))).resolves.toEqual({
      ok: false,
      code: "validation",
    });
    expect(mocks.call).not.toHaveBeenCalled();
  });

  it("rejects an unsupported or oversized photo before the gateway call", async () => {
    const wrongType = profileBody();
    wrongType.set("photo", new File(["notes"], "notes.txt", { type: "text/plain" }));
    await expect(saveProfile(wrongType)).resolves.toEqual({ ok: false, code: "photo" });

    const oversized = profileBody();
    oversized.set(
      "photo",
      new File([new Uint8Array(6 * 1024 * 1024)], "large.png", { type: "image/png" }),
    );
    await expect(saveProfile(oversized)).resolves.toEqual({ ok: false, code: "photo" });
    expect(mocks.call).not.toHaveBeenCalled();
  });

  it("keeps the saved text profile when only the photo fails", async () => {
    mocks.call.mockImplementation((id: string) => {
      if (id === "updateCurrentUser") return Promise.resolve({ ok: true, data: {} });
      if (id === "getCurrentUser") {
        return Promise.resolve({ ok: true, data: { photoUrl: undefined } });
      }
      return Promise.resolve({
        ok: false,
        failure: { code: "server_error", status: 500, correlationId: "corr-1" },
      });
    });

    const body = profileBody();
    body.set("photo", new File([new Uint8Array(32)], "portrait.png", { type: "image/png" }));

    const outcome = await saveProfile(body);

    expect(outcome).toEqual({
      ok: false,
      code: "photo",
      profileSaved: true,
      correlationId: "corr-1",
    });
    expect(mocks.revalidatePath).not.toHaveBeenCalled();
  });

  it("replaces an existing photo and retries the upload after a 409", async () => {
    mocks.call.mockImplementation((id: string) => {
      if (id === "updateCurrentUser") return Promise.resolve({ ok: true, data: {} });
      if (id === "getCurrentUser") return Promise.resolve({ ok: true, data: {} });
      if (id === "uploadCurrentUserPhoto") {
        return Promise.resolve({ ok: false, failure: { code: "conflict", status: 409 } });
      }
      if (id === "replaceCurrentUserPhoto") return Promise.resolve({ ok: true, data: {} });
      return Promise.resolve({ ok: false, failure: { code: "server_error", status: 500 } });
    });

    const body = profileBody();
    body.set("photo", new File([new Uint8Array(32)], "portrait.png", { type: "image/png" }));

    await expect(saveProfile(body)).resolves.toEqual({
      ok: true,
      destination: "/onboarding/shadow",
    });
    expect(mocks.call).toHaveBeenCalledWith("replaceCurrentUserPhoto", expect.any(Object));
  });
});
