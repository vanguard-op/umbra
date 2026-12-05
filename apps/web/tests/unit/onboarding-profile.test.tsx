import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

import { ProfileForm } from "../../app/(onboarding)/onboarding/profile/profile-form";

const mocks = vi.hoisted(() => ({
  saveProfile: vi.fn(),
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("../../app/(onboarding)/onboarding/profile/actions", () => ({
  saveProfile: mocks.saveProfile,
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push, refresh: mocks.refresh }),
}));

const NAME = /Display name/;
const TIME_ZONES = ["Etc/UTC", "Europe/Berlin"] as const;

beforeAll(() => {
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    value: vi.fn(() => "blob:preview"),
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    value: vi.fn(),
  });
});

describe("Screen 4: Profile Setup", () => {
  beforeEach(() => {
    mocks.saveProfile.mockReset();
    mocks.push.mockReset();
    mocks.refresh.mockReset();
  });

  it("starts with the placeholder avatar and the saved profile values", () => {
    render(
      <ProfileForm
        initialDisplayName="Dana Whitfield"
        initialLocale="en-US"
        initialTimeZone="Etc/UTC"
        timeZones={TIME_ZONES}
      />,
    );

    expect(screen.getByRole("textbox", { name: NAME })).toHaveValue("Dana Whitfield");
    expect(screen.getByRole("button", { name: "Add a photo" })).toBeVisible();
    expect(screen.getByText("14 of 80")).toBeVisible();
    expect(screen.getByRole("combobox", { name: "Language" })).toHaveValue("en-US");
    expect(screen.getByRole("combobox", { name: "Time zone" })).toHaveValue("Etc/UTC");
  });

  it("shows the long-name count and disables Continue", () => {
    render(
      <ProfileForm
        initialDisplayName="Dana Whitfield"
        initialLocale="en-US"
        initialTimeZone="Etc/UTC"
        timeZones={TIME_ZONES}
      />,
    );

    fireEvent.change(screen.getByRole("textbox", { name: NAME }), {
      target: { value: "a".repeat(81) },
    });

    expect(screen.getByText("Keep your name to 80 characters or fewer. 81 of 80.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Continue" })).toBeDisabled();
  });

  it("rejects an unsupported or oversized photo without losing the name", async () => {
    render(
      <ProfileForm
        initialDisplayName="Dana Whitfield"
        initialLocale="en-US"
        initialTimeZone="Etc/UTC"
        timeZones={TIME_ZONES}
      />,
    );

    const input = screen.getByLabelText("Photo") as HTMLInputElement;
    const wrongType = new File(["hello"], "notes.txt", { type: "text/plain" });
    fireEvent.change(input, { target: { files: [wrongType] } });
    expect(await screen.findByText("Use a JPEG, PNG, or WebP image.")).toBeVisible();

    const oversized = new File([new Uint8Array(6 * 1024 * 1024)], "large.png", {
      type: "image/png",
    });
    fireEvent.change(input, { target: { files: [oversized] } });
    expect(await screen.findByText("That image is larger than 5 MB.")).toBeVisible();
    expect(screen.getByRole("textbox", { name: NAME })).toHaveValue("Dana Whitfield");
  });

  it("saves the profile and continues to Shadow Introduction", async () => {
    mocks.saveProfile.mockResolvedValue({
      ok: true,
      destination: "/onboarding/shadow",
    });
    render(
      <ProfileForm
        initialDisplayName="Dana Whitfield"
        initialLocale="en-GB"
        initialTimeZone="Etc/UTC"
        timeZones={TIME_ZONES}
      />,
    );

    fireEvent.change(screen.getByRole("combobox", { name: "Time zone" }), {
      target: { value: "Europe/Berlin" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() => expect(mocks.saveProfile).toHaveBeenCalledTimes(1));
    const body = mocks.saveProfile.mock.calls[0][0] as FormData;
    expect(body.get("displayName")).toBe("Dana Whitfield");
    expect(body.get("locale")).toBe("en-GB");
    expect(body.get("timeZone")).toBe("Europe/Berlin");
    await waitFor(() =>
      expect(mocks.push).toHaveBeenCalledWith("/onboarding/shadow"),
    );
  });

  it("keeps the text profile and offers retry or continue when the photo fails", async () => {
    mocks.saveProfile
      .mockResolvedValueOnce({ ok: false, code: "photo", profileSaved: true })
      .mockResolvedValueOnce({ ok: true, destination: "/onboarding/shadow" });
    render(
      <ProfileForm
        initialDisplayName="Dana Whitfield"
        initialLocale="en-US"
        initialTimeZone="Etc/UTC"
        timeZones={TIME_ZONES}
      />,
    );

    const input = screen.getByLabelText("Photo") as HTMLInputElement;
    const photo = new File([new Uint8Array(32)], "portrait.png", { type: "image/png" });
    fireEvent.change(input, { target: { files: [photo] } });

    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText("Your photo didn't upload")).toBeVisible();
    expect(screen.getByRole("button", { name: "Continue without a photo" })).toBeVisible();

    fireEvent.click(screen.getByRole("button", { name: "Continue without a photo" }));
    await waitFor(() => expect(mocks.saveProfile).toHaveBeenCalledTimes(2));
    const second = mocks.saveProfile.mock.calls[1][0] as FormData;
    expect(second.get("photo")).toBeNull();
    await waitFor(() =>
      expect(mocks.push).toHaveBeenCalledWith("/onboarding/shadow"),
    );
  });

  it("shows the save error with the entered values kept", async () => {
    mocks.saveProfile.mockResolvedValue({ ok: false, code: "network" });
    render(
      <ProfileForm
        initialDisplayName="Dana Whitfield"
        initialLocale="en-US"
        initialTimeZone="Etc/UTC"
        timeZones={TIME_ZONES}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText(/We couldn't reach Umbra/)).toBeVisible();
    expect(screen.getByRole("textbox", { name: NAME })).toHaveValue("Dana Whitfield");
  });
});
