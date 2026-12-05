import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  beginRegistration,
  completeRegistration,
  completeRegistrationWithCode,
  completeSignIn,
  sendRegistrationCode,
} from "../../app/(public)/sign-up/actions";

const mocks = vi.hoisted(() => ({
  call: vi.fn(),
  getPublicApi: vi.fn(),
  readAttestation: vi.fn(),
  clearAttestation: vi.fn(),
  writeSession: vi.fn(),
  sessionFromApi: vi.fn(),
}));

vi.mock("../../lib/api/server", () => ({
  getPublicApi: mocks.getPublicApi,
}));

vi.mock("../../lib/auth/session", () => ({
  writeSession: mocks.writeSession,
  sessionFromApi: mocks.sessionFromApi,
}));

vi.mock("../../app/(public)/attestation-cookie", () => ({
  readAttestation: mocks.readAttestation,
  clearAttestation: mocks.clearAttestation,
  storeAttestation: vi.fn(),
}));

const SESSION = {
  accessToken: "access",
  refreshToken: "refresh",
  tokenType: "Bearer",
  expiresIn: 1800,
  user: {
    id: "user-1",
    displayName: "Dana",
    email: "dana@example.com",
    locale: "en-US",
    role: "user",
    status: "active",
    createdAt: "2026-12-05T12:00:00.000Z",
  },
};

describe("Create Account actions (C-001, Screen 3)", () => {
  beforeEach(() => {
    mocks.call.mockReset();
    mocks.getPublicApi.mockReset();
    mocks.readAttestation.mockReset();
    mocks.clearAttestation.mockReset();
    mocks.writeSession.mockReset();
    mocks.sessionFromApi.mockReset();
    mocks.getPublicApi.mockReturnValue({ call: mocks.call });
    mocks.readAttestation.mockResolvedValue("attestation-token");
    mocks.sessionFromApi.mockReturnValue({ accessToken: "access" });
    mocks.writeSession.mockResolvedValue(undefined);
  });

  it("consumes the attestation token, writes the session, and opens Profile Setup", async () => {
    mocks.call.mockResolvedValue({ ok: true, data: SESSION });

    const outcome = await completeRegistration({
      email: "Dana@Example.com",
      challengeId: "challenge-1",
      credential: { id: "credential-1" },
    });

    expect(mocks.call).toHaveBeenCalledWith("registerAccount", {
      body: {
        email: "dana@example.com",
        attestationToken: "attestation-token",
        challengeId: "challenge-1",
        credential: { id: "credential-1" },
      },
    });
    expect(mocks.writeSession).toHaveBeenCalledWith({ accessToken: "access" });
    expect(mocks.clearAttestation).toHaveBeenCalled();
    expect(outcome).toEqual({ ok: true, destination: "/onboarding/profile" });
  });

  it("refuses registration when the age confirmation is missing", async () => {
    mocks.readAttestation.mockResolvedValue(null);

    const outcome = await completeRegistration({
      email: "dana@example.com",
      challengeId: "challenge-1",
      credential: {},
    });

    expect(mocks.call).not.toHaveBeenCalled();
    expect(outcome).toEqual({ ok: false, code: "attestation_missing" });
  });

  it("maps a duplicate account to the conflict state", async () => {
    mocks.call.mockResolvedValue({
      ok: false,
      failure: { code: "conflict", status: 409 },
    });

    const outcome = await completeRegistration({
      email: "dana@example.com",
      challengeId: "challenge-1",
      credential: {},
    });

    expect(outcome).toEqual({ ok: false, code: "conflict" });
    expect(mocks.writeSession).not.toHaveBeenCalled();
  });

  it("sends a visitor back to the age check when the consumed credential is rejected", async () => {
    mocks.call.mockResolvedValue({
      ok: false,
      failure: { code: "bad_request", status: 400 },
    });

    const outcome = await completeRegistration({
      email: "dana@example.com",
      challengeId: "challenge-1",
      credential: {},
    });

    expect(outcome).toEqual({ ok: false, code: "attestation_missing" });
    expect(mocks.clearAttestation).toHaveBeenCalled();
  });

  it("keeps a rejected email code on the code step", async () => {
    mocks.call.mockResolvedValue({
      ok: false,
      failure: { code: "unauthenticated", status: 401 },
    });

    const outcome = await completeRegistrationWithCode({
      email: "dana@example.com",
      code: "000000",
    });

    expect(outcome).toEqual({ ok: false, code: "code" });
  });

  it("returns a valid email-code registration to the age check when the attestation expired", async () => {
    mocks.call.mockResolvedValue({
      ok: false,
      failure: { code: "bad_request", status: 400 },
    });

    const outcome = await completeRegistrationWithCode({
      email: "dana@example.com",
      code: "123456",
    });

    expect(outcome).toEqual({ ok: false, code: "attestation_missing" });
    expect(mocks.clearAttestation).toHaveBeenCalled();
  });

  it("completes registration with the email code", async () => {
    mocks.call.mockResolvedValue({ ok: true, data: SESSION });

    const outcome = await completeRegistrationWithCode({
      email: "dana@example.com",
      code: "123456",
    });

    expect(mocks.call).toHaveBeenCalledWith("createEmailCodeSession", {
      body: {
        email: "dana@example.com",
        code: "123456",
        attestationToken: "attestation-token",
      },
    });
    expect(outcome).toEqual({ ok: true, destination: "/onboarding/profile" });
  });

  it("returns a safe destination after sign-in", async () => {
    mocks.call.mockResolvedValue({ ok: true, data: SESSION });

    const outcome = await completeSignIn({
      challengeId: "challenge-1",
      credential: {},
      next: "/threads/thread-1",
    });

    expect(outcome).toEqual({ ok: true, destination: "/threads/thread-1" });
  });

  it("drops an external return target after sign-in", async () => {
    mocks.call.mockResolvedValue({ ok: true, data: SESSION });

    const outcome = await completeSignIn({
      challengeId: "challenge-1",
      credential: {},
      next: "https://example.com/phish",
    });

    expect(outcome).toEqual({ ok: true, destination: "/home" });
  });

  it("validates the address before asking for a challenge or sending a code", async () => {
    await expect(beginRegistration("not-an-email")).resolves.toEqual({
      ok: false,
      code: "validation",
    });
    await expect(sendRegistrationCode("not-an-email")).resolves.toEqual({
      ok: false,
      code: "validation",
    });
    expect(mocks.call).not.toHaveBeenCalled();
  });
});
