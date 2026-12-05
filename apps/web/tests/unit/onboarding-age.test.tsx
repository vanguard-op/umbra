import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AgeForm } from "../../app/(public)/age/age-form";

const mocks = vi.hoisted(() => ({
  submitAgeAttestation: vi.fn(),
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("../../app/(public)/age/actions", () => ({
  submitAgeAttestation: mocks.submitAgeAttestation,
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push, refresh: mocks.refresh }),
}));

describe("Screen 2: Age Attestation", () => {
  beforeEach(() => {
    mocks.submitAgeAttestation.mockReset();
    mocks.push.mockReset();
    mocks.refresh.mockReset();
  });

  it("keeps Continue disabled until the adult statement is confirmed", () => {
    render(<AgeForm pending={false} />);

    const continueButton = screen.getByRole("button", { name: "Continue" });
    expect(continueButton).toBeDisabled();

    fireEvent.click(screen.getByRole("checkbox", { name: "I'm 18 or older." }));
    expect(continueButton).toBeEnabled();
  });

  it("records a true statement and advances to Create Account", async () => {
    mocks.submitAgeAttestation.mockResolvedValue({ ok: true, destination: "/sign-up" });
    render(<AgeForm pending={false} />);

    fireEvent.click(screen.getByRole("checkbox", { name: "I'm 18 or older." }));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() => expect(mocks.submitAgeAttestation).toHaveBeenCalledWith(true));
    await waitFor(() => expect(mocks.push).toHaveBeenCalledWith("/sign-up"));
  });

  it("shows the declared under-age notice with no way forward", async () => {
    mocks.submitAgeAttestation.mockResolvedValue({ ok: false, code: "under_age" });
    render(<AgeForm pending={false} />);

    fireEvent.click(screen.getByRole("button", { name: "I'm under 18" }));

    expect(
      await screen.findByRole("heading", { level: 2, name: "Umbra is for adults" }),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "Back to Welcome" })).toHaveAttribute(
      "href",
      "/welcome?ageFloor=1",
    );
    expect(screen.queryByRole("button", { name: "Continue" })).not.toBeInTheDocument();
  });

  it("shows an inline retry and support path when the statement cannot be recorded", async () => {
    mocks.submitAgeAttestation.mockResolvedValue({ ok: false, code: "network" });
    render(<AgeForm pending={false} />);

    fireEvent.click(screen.getByRole("checkbox", { name: "I'm 18 or older." }));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "We couldn't reach Umbra",
    );
    expect(screen.getByRole("button", { name: "Try again" })).toBeVisible();
    expect(screen.getByRole("link", { name: "Contact support" })).toHaveAttribute(
      "href",
      "mailto:support@umbra.app",
    );
  });

  it("shows the pending-account explanation for a session without an attestation", () => {
    render(<AgeForm pending />);

    expect(
      screen.getByRole("heading", { level: 1, name: "Finish confirming your age" }),
    ).toBeVisible();
    expect(screen.getByText(/can't add friends, send messages/)).toBeVisible();
  });
});
