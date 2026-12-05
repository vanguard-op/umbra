import { beforeEach, describe, expect, it, vi } from "vitest";

import { submitAgeAttestation } from "../../app/(public)/age/actions";

const mocks = vi.hoisted(() => ({
  publicCall: vi.fn(),
  sessionCall: vi.fn(),
  getSessionApi: vi.fn(),
  storeAttestation: vi.fn(),
}));

vi.mock("../../lib/api/server", () => ({
  getPublicApi: () => ({ call: mocks.publicCall }),
  getSessionApi: mocks.getSessionApi,
}));

vi.mock("../../app/(public)/attestation-cookie", () => ({
  storeAttestation: mocks.storeAttestation,
  readAttestation: vi.fn(),
  clearAttestation: vi.fn(),
}));

describe("Age Attestation actions (FEAT-001, EVT-002)", () => {
  beforeEach(() => {
    mocks.publicCall.mockReset();
    mocks.sessionCall.mockReset();
    mocks.getSessionApi.mockReset();
    mocks.storeAttestation.mockReset();
    mocks.getSessionApi.mockResolvedValue(null);
  });

  it("stores the single-use token and advances a public visitor to Create Account", async () => {
    mocks.publicCall.mockResolvedValue({
      ok: true,
      data: {
        attestationToken: "attestation-token",
        expiresAt: "2026-12-05T12:00:00.000Z",
      },
    });

    const outcome = await submitAgeAttestation(true);

    expect(mocks.publicCall).toHaveBeenCalledWith("createAgeAttestation", {
      body: { isAdult: true },
    });
    expect(mocks.storeAttestation).toHaveBeenCalledWith(
      "attestation-token",
      "2026-12-05T12:00:00.000Z",
    );
    expect(outcome).toEqual({ ok: true, destination: "/sign-up" });
  });

  it("maps the gateway's age floor response to the under-age notice", async () => {
    mocks.publicCall.mockResolvedValue({
      ok: false,
      failure: { code: "forbidden", status: 403 },
    });

    await expect(submitAgeAttestation(false)).resolves.toEqual({
      ok: false,
      code: "under_age",
    });
  });

  it("records a pending account through its bearer session and returns Home", async () => {
    mocks.getSessionApi.mockResolvedValue({
      client: { call: mocks.sessionCall },
      session: {},
    });
    mocks.sessionCall.mockResolvedValue({
      ok: true,
      data: { attestationToken: "token", expiresAt: "2026-12-05T12:00:00.000Z" },
    });

    const outcome = await submitAgeAttestation(true);

    expect(mocks.sessionCall).toHaveBeenCalledWith("createAgeAttestation", {
      body: { isAdult: true },
    });
    expect(mocks.storeAttestation).not.toHaveBeenCalled();
    expect(outcome).toEqual({ ok: true, destination: "/home" });
  });

  it("maps a lost connection to the retry state", async () => {
    mocks.publicCall.mockResolvedValue({
      ok: false,
      failure: { code: "network", status: 0 },
    });

    await expect(submitAgeAttestation(true)).resolves.toEqual({
      ok: false,
      code: "network",
    });
  });
});
