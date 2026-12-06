import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const shadowActions = vi.hoisted(() => ({
  previewShadow: vi.fn(),
  saveShadow: vi.fn(),
}));

const navigation = vi.hoisted(() => ({
  push: vi.fn(),
  refresh: vi.fn(),
  back: vi.fn(),
}));

vi.mock("../../app/(onboarding)/onboarding/shadow/actions", () => shadowActions);
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

import { ShadowForm } from "../../app/(onboarding)/onboarding/shadow/shadow-form";

beforeEach(() => {
  shadowActions.previewShadow.mockReset();
  shadowActions.saveShadow.mockReset();
  shadowActions.previewShadow.mockImplementation(
    async (tone: "plain" | "warm" | "formal") => ({
      ok: true,
      text: `${tone} generated sample`,
      generated: true,
    }),
  );
  navigation.push.mockClear();
  navigation.refresh.mockClear();
});

describe("Shadow Introduction (Screen 5)", () => {
  it("shows the generated preview and keeps Continue disabled until the shadow is named", async () => {
    render(<ShadowForm initial={null} loadError={false} />);

    expect(await screen.findByText("plain generated sample")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Continue to Home" })).toBeDisabled();

    fireEvent.change(screen.getByLabelText("Shadow name"), {
      target: { value: "Morrow" },
    });
    expect(screen.getByRole("button", { name: "Continue to Home" })).toBeEnabled();
  });

  it("updates the preview beside the tone choice", async () => {
    render(<ShadowForm initial={null} loadError={false} />);
    await screen.findByText("plain generated sample");

    fireEvent.click(screen.getByRole("radio", { name: /Warm/ }));

    expect(await screen.findByText("warm generated sample")).toBeInTheDocument();
    expect(shadowActions.previewShadow).toHaveBeenCalledWith("warm");
  });

  it("saves the name and tone and opens Home", async () => {
    shadowActions.saveShadow.mockResolvedValue({ ok: true, destination: "/home" });

    render(<ShadowForm initial={null} loadError={false} />);
    fireEvent.change(screen.getByLabelText("Shadow name"), {
      target: { value: "Morrow" },
    });
    fireEvent.click(screen.getByRole("radio", { name: /Formal/ }));
    fireEvent.click(screen.getByRole("button", { name: "Continue to Home" }));

    await waitFor(() => expect(navigation.push).toHaveBeenCalledWith("/home"));
    expect(shadowActions.saveShadow).toHaveBeenCalledWith({
      name: "Morrow",
      tone: "formal",
    });
  });

  it("falls back to a written sample when the model is unavailable", async () => {
    shadowActions.previewShadow.mockResolvedValue({
      ok: false,
      code: "unavailable",
    });

    render(<ShadowForm initial={null} loadError={false} />);

    expect(
      await screen.findByText(/Dana will take a look and reply by Thursday/),
    ).toBeInTheDocument();
    expect(
      screen.getByText("This is a written sample, not a generated one."),
    ).toBeInTheDocument();
  });

  it("keeps the invite return path after the shadow is named", async () => {
    shadowActions.saveShadow.mockResolvedValue({ ok: true, destination: "/home" });

    render(<ShadowForm initial={null} loadError={false} next="/invite/token-1" />);
    fireEvent.change(screen.getByLabelText("Shadow name"), {
      target: { value: "Morrow" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue to Home" }));

    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith("/invite/token-1"),
    );
  });
});
