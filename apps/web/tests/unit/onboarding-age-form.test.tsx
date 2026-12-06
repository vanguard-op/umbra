import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const ageActions = vi.hoisted(() => ({
  submitAgeAttestation: vi.fn(),
}));

const navigation = vi.hoisted(() => ({
  push: vi.fn(),
  refresh: vi.fn(),
  back: vi.fn(),
}));

vi.mock("../../app/(public)/age/actions", () => ageActions);
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

import { AgeForm } from "../../app/(public)/age/age-form";

beforeEach(() => {
  ageActions.submitAgeAttestation.mockReset();
  navigation.push.mockClear();
  navigation.refresh.mockClear();
});

describe("Age Attestation (Screen 2)", () => {
  it("keeps Continue disabled until the adult statement is checked", () => {
    render(<AgeForm />);

    const continueButton = screen.getByRole("button", { name: "Continue" });
    expect(continueButton).toBeDisabled();

    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/ }));
    expect(continueButton).toBeEnabled();
  });

  it("records the attestation and moves to Create Account", async () => {
    ageActions.submitAgeAttestation.mockResolvedValue({
      ok: true,
      destination: "/sign-up",
    });

    render(<AgeForm />);
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/ }));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() => expect(navigation.push).toHaveBeenCalledWith("/sign-up"));
    expect(ageActions.submitAgeAttestation).toHaveBeenCalledWith(true);
  });

  it("keeps a return path through the attestation", async () => {
    ageActions.submitAgeAttestation.mockResolvedValue({
      ok: true,
      destination: "/sign-up",
    });

    render(<AgeForm next="/invite/token-1" />);
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/ }));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith(
        `/sign-up?next=${encodeURIComponent("/invite/token-1")}`,
      ),
    );
  });

  it("returns a pending account to the blocked route after attestation", async () => {
    ageActions.submitAgeAttestation.mockResolvedValue({
      ok: true,
      destination: "/home",
    });

    render(<AgeForm pending next="/invite/token-1" />);
    fireEvent.click(screen.getByRole("checkbox", { name: /18 or older/ }));
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith("/invite/token-1"),
    );
  });

  it("shows the age floor with no forward action when the visitor is under 18", () => {
    render(<AgeForm />);

    fireEvent.click(screen.getByRole("button", { name: "I'm under 18" }));

    expect(screen.getByText("Umbra is for adults")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to Welcome" })).toHaveAttribute(
      "href",
      "/welcome?under_age=1",
    );
    expect(screen.queryByRole("button", { name: "Continue" })).not.toBeInTheDocument();
  });

  it("keeps the checked statement and offers a retry after a failed write", async () => {
    ageActions.submitAgeAttestation.mockResolvedValue({ ok: false, code: "network" });

    render(<AgeForm />);
    const checkbox = screen.getByRole("checkbox", { name: /18 or older/ });
    fireEvent.click(checkbox);
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() =>
      expect(screen.getByText(/We couldn't reach Umbra/)).toBeInTheDocument(),
    );
    expect(checkbox).toBeChecked();
    expect(screen.getByRole("button", { name: "Try again" })).toBeEnabled();
  });
});
