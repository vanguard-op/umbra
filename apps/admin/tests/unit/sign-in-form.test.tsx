import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { SignInForm } from "../../components/sign-in/sign-in-form";

const mocks = vi.hoisted(() => ({
  beginSignIn: vi.fn(),
  verifySecondFactor: vi.fn(),
  resendSecondFactor: vi.fn(),
  replace: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("../../app/actions/sign-in", () => ({
  beginSignIn: mocks.beginSignIn,
  verifySecondFactor: mocks.verifySecondFactor,
  resendSecondFactor: mocks.resendSecondFactor,
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: mocks.replace, refresh: mocks.refresh }),
}));

function enterEmail(value = "rae@umbra.app") {
  fireEvent.change(screen.getByRole("textbox", { name: /Staff email/ }), {
    target: { value },
  });
}

function enterCode(value = "123456") {
  fireEvent.change(screen.getByRole("textbox", { name: /One-time code/ }), {
    target: { value },
  });
}

describe("Screen 19: staff sign-in", () => {
  beforeEach(() => {
    for (const mock of Object.values(mocks)) mock.mockReset();
  });

  it("opens in the empty default state with Continue disabled", () => {
    render(<SignInForm />);

    expect(screen.getByRole("textbox", { name: /Staff email/ })).toHaveValue("");
    expect(screen.getByRole("button", { name: "Continue" })).toBeDisabled();
  });

  it("moves to the second-factor step and offers a resend", async () => {
    mocks.beginSignIn.mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      expiresAt: "2026-12-05T12:05:00.000Z",
    });
    render(<SignInForm next="/admin/reports/case-1" />);

    enterEmail();
    expect(screen.getByRole("button", { name: "Continue" })).toBeEnabled();
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByRole("textbox", { name: /One-time code/ })).toBeVisible();
    expect(screen.getByText(/We sent a one-time code/)).toBeVisible();
    expect(screen.getByRole("button", { name: "Send a new code" })).toBeVisible();
    expect(mocks.beginSignIn).toHaveBeenCalledWith("rae@umbra.app");
  });

  it("locks the fields and shows progress while the second factor verifies", async () => {
    mocks.beginSignIn.mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      expiresAt: "2026-12-05T12:05:00.000Z",
    });
    let resolveVerify: (value: { ok: true; destination: string }) => void = () => {};
    mocks.verifySecondFactor.mockReturnValue(
      new Promise((resolve) => {
        resolveVerify = resolve;
      }),
    );

    render(<SignInForm />);
    enterEmail();
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    const codeField = await screen.findByRole("textbox", { name: /One-time code/ });
    enterCode();
    fireEvent.click(screen.getByRole("button", { name: "Verify code" }));

    const verifyButton = screen.getByRole("button", { name: "Verify code" });
    await waitFor(() => expect(verifyButton).toHaveAttribute("aria-busy", "true"));
    expect(verifyButton).toBeDisabled();
    expect(codeField).toBeDisabled();

    resolveVerify({ ok: true, destination: "/admin/reports/case-1" });
    await waitFor(() =>
      expect(mocks.replace).toHaveBeenCalledWith("/admin/reports/case-1"),
    );
    expect(mocks.refresh).toHaveBeenCalled();
  });

  it("renders one denied state and keeps the code step for a retry", async () => {
    mocks.beginSignIn.mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      expiresAt: "2026-12-05T12:05:00.000Z",
    });
    mocks.verifySecondFactor.mockResolvedValue({ ok: false, code: "denied" });

    render(<SignInForm />);
    enterEmail();
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    await screen.findByRole("textbox", { name: /One-time code/ });
    enterCode("000000");
    fireEvent.click(screen.getByRole("button", { name: "Verify code" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Access denied");
    expect(screen.getByRole("button", { name: "Try again" })).toBeVisible();
  });

  it("renders the identity-service error with a retry", async () => {
    mocks.beginSignIn.mockResolvedValue({ ok: false, code: "network" });

    render(<SignInForm />);
    enterEmail();
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText("The identity service is unavailable")).toBeVisible();
    expect(screen.getByRole("button", { name: "Try again" })).toBeVisible();
  });

  it("states that an expired session discarded the in-flight case action", () => {
    render(<SignInForm expired />);

    expect(screen.getByText("Your session expired")).toBeVisible();
    expect(screen.getByText(/case action was not applied/)).toBeVisible();
  });
});
