import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { SignUpForm } from "../../app/(public)/sign-up/sign-up-form";

const mocks = vi.hoisted(() => ({
  beginRegistration: vi.fn(),
  completeRegistration: vi.fn(),
  sendRegistrationCode: vi.fn(),
  completeRegistrationWithCode: vi.fn(),
  beginSignIn: vi.fn(),
  completeSignIn: vi.fn(),
  sendSignInCode: vi.fn(),
  completeSignInWithCode: vi.fn(),
  passkeysAvailable: vi.fn(),
  createPasskey: vi.fn(),
  getAssertion: vi.fn(),
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("../../app/(public)/sign-up/actions", () => ({
  beginRegistration: mocks.beginRegistration,
  completeRegistration: mocks.completeRegistration,
  sendRegistrationCode: mocks.sendRegistrationCode,
  completeRegistrationWithCode: mocks.completeRegistrationWithCode,
  beginSignIn: mocks.beginSignIn,
  completeSignIn: mocks.completeSignIn,
  sendSignInCode: mocks.sendSignInCode,
  completeSignInWithCode: mocks.completeSignInWithCode,
}));

vi.mock("../../app/(public)/sign-up/webauthn", () => ({
  passkeysAvailable: mocks.passkeysAvailable,
  createPasskey: mocks.createPasskey,
  getAssertion: mocks.getAssertion,
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push, refresh: mocks.refresh }),
}));

const EMAIL = /Email address/;
const CODE = /Six-digit code/;

function fillEmail(value = "dana@example.com") {
  fireEvent.change(screen.getByRole("textbox", { name: EMAIL }), {
    target: { value },
  });
}

function fillCode(value = "123456") {
  fireEvent.change(screen.getByRole("textbox", { name: CODE }), {
    target: { value },
  });
}

describe("Screen 3: Create Account", () => {
  beforeEach(() => {
    for (const mock of Object.values(mocks)) mock.mockReset();
    mocks.passkeysAvailable.mockReturnValue(false);
    mocks.push.mockReset();
    mocks.refresh.mockReset();
  });

  it("falls into the declared email-code state when the browser cannot create a passkey", async () => {
    render(<SignUpForm initialMode="create" />);

    expect(
      await screen.findByText(/This browser can't create a passkey/),
    ).toBeVisible();
    expect(screen.getByRole("textbox", { name: EMAIL })).toBeVisible();
    expect(screen.getByRole("textbox", { name: CODE })).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Create account with a code" }),
    ).toBeDisabled();
  });

  it("sends a code and completes registration with it", async () => {
    mocks.sendRegistrationCode.mockResolvedValue({ ok: true });
    mocks.completeRegistrationWithCode.mockResolvedValue({
      ok: true,
      destination: "/onboarding/profile",
    });
    render(<SignUpForm initialMode="create" />);

    await screen.findByText(/This browser can't create a passkey/);
    fillEmail();
    fireEvent.click(screen.getByRole("button", { name: "Send code" }));

    expect(await screen.findByText("Check your email")).toBeVisible();
    expect(mocks.sendRegistrationCode).toHaveBeenCalledWith("dana@example.com");

    fillCode();
    fireEvent.click(screen.getByRole("button", { name: "Create account with a code" }));

    await waitFor(() =>
      expect(mocks.completeRegistrationWithCode).toHaveBeenCalledWith({
        email: "dana@example.com",
        code: "123456",
      }),
    );
    await waitFor(() =>
      expect(mocks.push).toHaveBeenCalledWith("/onboarding/profile"),
    );
  });

  it("keeps the email and offers sign-in when the address already exists", async () => {
    mocks.completeRegistrationWithCode.mockResolvedValue({
      ok: false,
      code: "conflict",
    });
    render(<SignUpForm initialMode="create" />);

    await screen.findByText(/This browser can't create a passkey/);
    fillEmail();
    fillCode();
    fireEvent.click(screen.getByRole("button", { name: "Create account with a code" }));

    expect(await screen.findByText("That email already has an account")).toBeVisible();
    expect(screen.getByRole("textbox", { name: EMAIL })).toHaveValue("dana@example.com");

    fireEvent.click(screen.getByRole("button", { name: "Sign in instead" }));
    expect(
      screen.getByRole("heading", { level: 1, name: "Welcome back" }),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Sign in with a code" }),
    ).toBeVisible();
  });

  it("creates the account with a passkey when the browser supports one", async () => {
    mocks.passkeysAvailable.mockReturnValue(true);
    mocks.beginRegistration.mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      publicKey: { challenge: "AQID" },
      expiresAt: "2026-12-05T12:00:00.000Z",
    });
    mocks.createPasskey.mockResolvedValue({
      id: "credential-1",
      rawId: "credential-1",
      type: "public-key",
      transports: ["internal"],
      response: { clientDataJSON: "client", attestationObject: "attestation" },
    });
    mocks.completeRegistration.mockResolvedValue({
      ok: true,
      destination: "/onboarding/profile",
    });

    render(<SignUpForm initialMode="create" />);

    expect(
      screen.getByRole("button", { name: "Use an email code instead" }),
    ).toBeVisible();
    fillEmail();
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    await waitFor(() =>
      expect(mocks.beginRegistration).toHaveBeenCalledWith("dana@example.com"),
    );
    await waitFor(() =>
      expect(mocks.completeRegistration).toHaveBeenCalledWith({
        email: "dana@example.com",
        challengeId: "challenge-1",
        credential: {
          id: "credential-1",
          rawId: "credential-1",
          type: "public-key",
          transports: ["internal"],
          response: { clientDataJSON: "client", attestationObject: "attestation" },
        },
      }),
    );
    await waitFor(() =>
      expect(mocks.push).toHaveBeenCalledWith("/onboarding/profile"),
    );
  });

  it("shows the passkey cancellation state with the code fallback", async () => {
    mocks.passkeysAvailable.mockReturnValue(true);
    mocks.beginRegistration.mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      publicKey: { challenge: "AQID" },
      expiresAt: "2026-12-05T12:00:00.000Z",
    });
    mocks.createPasskey.mockRejectedValue(new DOMException("canceled", "NotAllowedError"));

    render(<SignUpForm initialMode="create" />);
    fillEmail();
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("That passkey didn't work")).toBeVisible();
    expect(
      within(screen.getByRole("status")).getByRole("button", {
        name: "Use an email code instead",
      }),
    ).toBeVisible();
  });
});
