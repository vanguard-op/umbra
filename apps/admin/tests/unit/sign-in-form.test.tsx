import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { SignInForm, type SignInFormActions } from "../../components/sign-in/sign-in-form";

const navigation = vi.hoisted(() => ({
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

function actions(): SignInFormActions {
  return {
    begin: vi.fn(),
    verify: vi.fn(),
    resend: vi.fn(),
  };
}

describe("staff sign-in form (Screen 19, NFR-013)", () => {
  beforeEach(() => {
    navigation.push.mockReset();
    navigation.refresh.mockReset();
  });

  it("starts empty with Continue disabled and opens the second-factor step", async () => {
    const api = actions();
    vi.mocked(api.begin).mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      expiresAt: "2026-12-05T12:05:00.000Z",
    });

    render(<SignInForm actions={api} nextPath="/admin" />);

    expect(screen.getByLabelText("Staff email address")).toHaveValue("");
    expect(screen.getByRole("button", { name: "Continue" })).toBeDisabled();

    fireEvent.change(screen.getByLabelText("Staff email address"), {
      target: { value: "Rae@Umbra.App" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByLabelText("One-time code")).toBeInTheDocument();
    expect(api.begin).toHaveBeenCalledWith("Rae@Umbra.App");
    expect(screen.getByText("Rae@Umbra.App")).toBeInTheDocument();
  });

  it("returns one denied state for a rejected code and offers a retry", async () => {
    const api = actions();
    vi.mocked(api.begin).mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      expiresAt: "2026-12-05T12:05:00.000Z",
    });
    vi.mocked(api.verify).mockResolvedValue({ ok: false, code: "denied" });

    render(<SignInForm actions={api} nextPath="/admin/reports/case-1" />);

    fireEvent.change(screen.getByLabelText("Staff email address"), {
      target: { value: "rae@umbra.app" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.change(await screen.findByLabelText("One-time code"), {
      target: { value: "000000" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Open console" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Access denied");
    expect(alert).toHaveTextContent("did not open the console");
    expect(
      screen.getByRole("button", { name: "Try another code" }),
    ).toBeInTheDocument();
    expect(api.verify).toHaveBeenCalledWith({
      challengeId: "challenge-1",
      code: "000000",
      next: "/admin/reports/case-1",
    });
  });

  it("shows an inline identity error and retries the email step", async () => {
    const api = actions();
    vi.mocked(api.begin)
      .mockResolvedValueOnce({ ok: false, code: "network" })
      .mockResolvedValueOnce({
        ok: true,
        challengeId: "challenge-2",
        expiresAt: "2026-12-05T12:05:00.000Z",
      });

    render(<SignInForm actions={api} nextPath="/admin" />);

    fireEvent.change(screen.getByLabelText("Staff email address"), {
      target: { value: "rae@umbra.app" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "could not reach the identity service",
    );
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(await screen.findByLabelText("One-time code")).toBeInTheDocument();
    expect(api.begin).toHaveBeenCalledTimes(2);
  });

  it("renders the resend cooldown the server sends", async () => {
    const api = actions();
    vi.mocked(api.begin).mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      expiresAt: "2026-12-05T12:05:00.000Z",
    });
    vi.mocked(api.resend).mockResolvedValue({
      ok: false,
      code: "rate_limited",
      retryAfterSeconds: 42,
    });

    render(<SignInForm actions={api} nextPath="/admin" />);

    fireEvent.change(screen.getByLabelText("Staff email address"), {
      target: { value: "rae@umbra.app" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.click(await screen.findByRole("button", { name: "Resend code" }));

    expect(
      await screen.findByRole("button", { name: "Resend in 42s" }),
    ).toBeDisabled();
    expect(screen.getByRole("alert")).toHaveTextContent("Too many attempts");
  });

  it("starts the next route after a successful second factor", async () => {
    const api = actions();
    vi.mocked(api.begin).mockResolvedValue({
      ok: true,
      challengeId: "challenge-1",
      expiresAt: "2026-12-05T12:05:00.000Z",
    });
    vi.mocked(api.verify).mockResolvedValue({
      ok: true,
      destination: "/admin/reports/case-1",
    });

    render(<SignInForm actions={api} nextPath="/admin/reports/case-1" />);

    fireEvent.change(screen.getByLabelText("Staff email address"), {
      target: { value: "rae@umbra.app" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));
    fireEvent.change(await screen.findByLabelText("One-time code"), {
      target: { value: "123456" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Open console" }));

    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith("/admin/reports/case-1"),
    );
    expect(navigation.refresh).toHaveBeenCalled();
  });
});
