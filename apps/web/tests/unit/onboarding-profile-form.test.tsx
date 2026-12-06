import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const profileActions = vi.hoisted(() => ({
  saveProfile: vi.fn(),
}));

const navigation = vi.hoisted(() => ({
  push: vi.fn(),
  refresh: vi.fn(),
  back: vi.fn(),
}));

vi.mock("../../app/(onboarding)/onboarding/profile/actions", () => profileActions);
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

import { ProfileForm } from "../../app/(onboarding)/onboarding/profile/profile-form";

const PROFILE = {
  displayName: "Dana Whitfield",
  locale: "en-US" as const,
  timeZone: "Etc/UTC",
};

beforeEach(() => {
  profileActions.saveProfile.mockReset();
  navigation.push.mockClear();
  navigation.refresh.mockClear();
  URL.createObjectURL = vi.fn(() => "blob:preview");
  URL.revokeObjectURL = vi.fn();
});

describe("Profile Setup (Screen 4)", () => {
  it("saves the name, locale, and time zone and moves to the shadow", async () => {
    profileActions.saveProfile.mockResolvedValue({
      ok: true,
      destination: "/onboarding/shadow",
    });

    render(
      <ProfileForm
        initial={PROFILE}
        timeZones={["Etc/UTC", "Europe/Berlin"]}
        loadError={false}
      />,
    );

    expect(screen.getByLabelText("Display name")).toHaveValue("Dana Whitfield");
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith("/onboarding/shadow"),
    );
    const data = profileActions.saveProfile.mock.calls[0]?.[0] as FormData;
    expect(data.get("displayName")).toBe("Dana Whitfield");
    expect(data.get("locale")).toBe("en-US");
    expect(data.get("timeZone")).toBeTruthy();
  });

  it("counts a long name and disables Continue past 80 characters", () => {
    render(
      <ProfileForm initial={PROFILE} timeZones={["Etc/UTC"]} loadError={false} />,
    );

    fireEvent.change(screen.getByLabelText("Display name"), {
      target: { value: "x".repeat(81) },
    });

    expect(screen.getByText("Keep your name to 80 characters or fewer.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Continue" })).toBeDisabled();
  });

  it("rejects a photo over five megabytes and keeps the text profile editable", () => {
    const { container } = render(
      <ProfileForm initial={PROFILE} timeZones={["Etc/UTC"]} loadError={false} />,
    );
    const input = container.querySelector('input[type="file"]');
    expect(input).not.toBeNull();
    const file = new File(["x"], "photo.png", { type: "image/png" });
    Object.defineProperty(file, "size", { value: 5 * 1024 * 1024 + 1 });

    fireEvent.change(input as HTMLInputElement, { target: { files: [file] } });

    expect(screen.getByText("That image is larger than 5 MB.")).toBeInTheDocument();
    expect(screen.getByLabelText("Display name")).toHaveValue("Dana Whitfield");
  });

  it("keeps the profile and offers retry when only the photo fails", async () => {
    profileActions.saveProfile.mockResolvedValue({
      ok: false,
      code: "photo",
      profileSaved: true,
    });

    const { container } = render(
      <ProfileForm initial={PROFILE} timeZones={["Etc/UTC"]} loadError={false} />,
    );
    const input = container.querySelector('input[type="file"]');
    const file = new File(["x"], "photo.png", { type: "image/png" });
    fireEvent.change(input as HTMLInputElement, { target: { files: [file] } });
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(
      await screen.findByText("Your photo didn't upload"),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try the photo again" })).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Continue without a photo" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Display name")).toHaveValue("Dana Whitfield");
  });

  it("shows the save error inline with a retry and preserves the values", async () => {
    profileActions.saveProfile.mockResolvedValue({ ok: false, code: "network" });

    render(
      <ProfileForm initial={PROFILE} timeZones={["Etc/UTC"]} loadError={false} />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    expect(await screen.findByText(/We couldn't reach Umbra/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
    expect(screen.getByLabelText("Display name")).toHaveValue("Dana Whitfield");
  });

  it("keeps the invite return path through onboarding", async () => {
    profileActions.saveProfile.mockResolvedValue({
      ok: true,
      destination: "/onboarding/shadow",
    });

    render(
      <ProfileForm
        initial={PROFILE}
        timeZones={["Etc/UTC"]}
        loadError={false}
        next="/invite/token-1"
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Continue" }));

    await waitFor(() =>
      expect(navigation.push).toHaveBeenCalledWith(
        `/onboarding/shadow?next=${encodeURIComponent("/invite/token-1")}`,
      ),
    );
  });
});
