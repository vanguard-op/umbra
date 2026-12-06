import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const signUpActions = vi.hoisted(() => ({
  beginRegistration: vi.fn(),
  beginSignIn: vi.fn(),
  completeRegistration: vi.fn(),
  completeRegistrationWithCode: vi.fn(),
  completeSignIn: vi.fn(),
  completeSignInWithCode: vi.fn(),
  sendRegistrationCode: vi.fn(),
  sendSignInCode: vi.fn(),
}));

const webauthn = vi.hoisted(() => ({
  createPasskey: vi.fn(),
  getAssertion: vi.fn(),
  passkeysAvailable: vi.fn(),
}));

const navigation = vi.hoisted(() => ({
  push: vi.fn(),
  refresh: vi.fn(),
  back: vi.fn(),
}));

vi.mock("../../app/(public)/sign-up/actions", () => signUpActions);
vi.mock("../../app/(public)/sign-up/webauthn", () => webauthn);
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

import { SignUpForm } from "../../app/(public)/sign-up/sign-up-form";

const CHALLENGE = {
  ok: true as const,
  challengeId: "challenge-1",
  publicKey: { challenge: "abc" },
  expiresAt: "2030-01-01T00:00:00.000Z",
};

beforeEach(() => {
  Object.values(signUpActions).forEach((mock) => mock.mockReset());
  Object.values(webauthn).forEach((mock) => mock.mockReset());
  webauthn.passkeysAvailable.mockReturnValue(true);
  navigation.push.mockClear();
  navigation.refresh.mockClear();
});

describe("Create Account (Screen 3)", () => {
  it("validates the address before asking for a passkey", async () => {
    render(<SignUpForm mode="create" attestationAvailable />);

    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "not-an-email" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByText("Enter a valid email address.")).toBeInTheDocument();
    expect(signUpActions.beginRegistration).not.toHaveBeenCalled();
  });

  it("switches a duplicate address to sign-in and keeps the value", async () => {
    signUpActions.beginRegistration.mockResolvedValue(CHALLENGE);
    webauthn.createPasskey.mockResolvedValue({ id: "credential-1" });
    signUpActions.completeRegistration.mockResolvedValue({
      ok: false,
      code: "conflict",
    });

    render(<SignUpForm mode="create" attestationAvailable />);
    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "dana@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("That email already has an account");
    expect(screen.getByLabelText("Email address")).toHaveValue("dana@example.com");

    fireEvent.click(within(alert).getByRole("button", { name: "Sign in instead" }));

    expect(screen.getByRole("heading", { level: 1, name: "Welcome back" })).toBeInTheDocument();
  });

  it("falls back to a one-time email code when the browser has no passkey", async () => {
    webauthn.passkeysAvailable.mockReturnValue(false);
    signUpActions.sendRegistrationCode.mockResolvedValue({ ok: true });
    signUpActions.completeRegistrationWithCode.mockResolvedValue({
      ok: true,
      destination: "/onboarding/profile",
    });

    render(<SignUpForm mode="create" attestationAvailable />);
    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "dana@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(
      await screen.findByText(/This browser can't create a passkey/),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Send code" }));

    expect(await screen.findByText("Check your email")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Six-digit code"), {
      target: { value: "123456" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account with a code" }));

    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith("/onboarding/profile"),
    );
    expect(signUpActions.completeRegistrationWithCode).toHaveBeenCalledWith({
      email: "dana@example.com",
      code: "123456",
    });
  });

  it("keeps the invite return path through account creation", async () => {
    signUpActions.beginRegistration.mockResolvedValue(CHALLENGE);
    webauthn.createPasskey.mockResolvedValue({ id: "credential-1" });
    signUpActions.completeRegistration.mockResolvedValue({
      ok: true,
      destination: "/onboarding/profile",
    });

    render(
      <SignUpForm mode="create" attestationAvailable next="/invite/token-1" />,
    );
    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "dana@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith(
        `/onboarding/profile?next=${encodeURIComponent("/invite/token-1")}`,
      ),
    );
  });

  it("explains that a missing attestation must be confirmed again", () => {
    render(<SignUpForm mode="create" attestationAvailable={false} />);

    expect(screen.getByText(/Your age confirmation expired/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Confirm your age again" })).toHaveAttribute(
      "href",
      "/age",
    );
  });
});
