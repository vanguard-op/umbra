import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ShadowForm } from "../../app/(onboarding)/onboarding/shadow/shadow-form";

const mocks = vi.hoisted(() => ({
  previewShadow: vi.fn(),
  saveShadow: vi.fn(),
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("../../app/(onboarding)/onboarding/shadow/actions", () => ({
  previewShadow: mocks.previewShadow,
  saveShadow: mocks.saveShadow,
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push, refresh: mocks.refresh }),
}));

const NAME = /Shadow name/;

describe("Screen 5: Shadow Introduction", () => {
  beforeEach(() => {
    mocks.previewShadow.mockReset();
    mocks.saveShadow.mockReset();
    mocks.push.mockReset();
    mocks.refresh.mockReset();
    mocks.previewShadow.mockResolvedValue({
      ok: true,
      text: "Dana will reply by Thursday.",
      generated: true,
    });
  });

  it("previews the chosen tone beside the tone choice", async () => {
    render(
      <ShadowForm
        initialName="Morrow"
        initialTone="plain"
        illustrationSrc="/name-card.png"
      />,
    );

    expect(await screen.findByText("Dana will reply by Thursday.")).toBeVisible();
    expect(mocks.previewShadow).toHaveBeenCalledWith("plain");
    expect(screen.getByText("A sample of how Morrow might sound.")).toBeVisible();
  });

  it("disables Continue when the shadow has no name", () => {
    render(
      <ShadowForm
        initialName="Morrow"
        initialTone="plain"
        illustrationSrc="/name-card.png"
      />,
    );

    fireEvent.change(screen.getByRole("textbox", { name: NAME }), {
      target: { value: "   " },
    });
    expect(screen.getByRole("button", { name: "Continue to Home" })).toBeDisabled();
  });

  it("requests a new preview when the tone changes", async () => {
    render(
      <ShadowForm
        initialName="Morrow"
        initialTone="plain"
        illustrationSrc="/name-card.png"
      />,
    );

    await screen.findByText("Dana will reply by Thursday.");
    fireEvent.click(screen.getByRole("radio", { name: "Warm" }));

    await waitFor(() => expect(mocks.previewShadow).toHaveBeenCalledWith("warm"));
  });

  it("shows the written sample with a note when the model is unavailable", async () => {
    mocks.previewShadow.mockResolvedValue({ ok: false, code: "unavailable" });
    render(
      <ShadowForm
        initialName="Morrow"
        initialTone="plain"
        illustrationSrc="/name-card.png"
      />,
    );

    expect(
      await screen.findByText(
        "Dana will take a look and reply by Thursday. I'll pass on anything you need.",
      ),
    ).toBeVisible();
    expect(
      screen.getByText("This is a written sample, not a generated one."),
    ).toBeVisible();
  });

  it("saves the shadow and opens Home", async () => {
    mocks.saveShadow.mockResolvedValue({ ok: true, destination: "/home" });
    render(
      <ShadowForm
        initialName="Morrow"
        initialTone="warm"
        illustrationSrc="/name-card.png"
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Continue to Home" }));

    await waitFor(() =>
      expect(mocks.saveShadow).toHaveBeenCalledWith({ name: "Morrow", tone: "warm" }),
    );
    await waitFor(() => expect(mocks.push).toHaveBeenCalledWith("/home"));
  });

  it("keeps the entered values when the save fails", async () => {
    mocks.saveShadow.mockResolvedValue({ ok: false, code: "network" });
    render(
      <ShadowForm
        initialName="Morrow"
        initialTone="plain"
        illustrationSrc="/name-card.png"
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Continue to Home" }));

    expect(await screen.findByText(/We couldn't reach Umbra/)).toBeVisible();
    expect(screen.getByRole("textbox", { name: NAME })).toHaveValue("Morrow");
  });
});
