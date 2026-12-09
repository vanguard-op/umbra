import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { SettingsView } from "../../app/(owner)/settings/settings-view";
import type { components } from "../../lib/api/schema";
import { shadowView, userView } from "./settings-fixtures";

type Shadow = components["schemas"]["Shadow"];
import { stubDialogs } from "./dialog-polyfill";

const saveProfile = vi.fn();
const saveNotification = vi.fn();
const saveVoice = vi.fn();
const previewVoice = vi.fn();
const signOut = vi.fn();

function renderSettings(
  options: { notification?: null; shadow?: Shadow | null } = {},
) {
  return render(
    <SettingsView
      user={userView()}
      notification={options.notification ?? null}
      shadow={options.shadow === undefined ? shadowView() : options.shadow}
      onSaveProfile={saveProfile}
      onSaveNotification={saveNotification}
      onSaveVoice={saveVoice}
      onPreviewVoice={previewVoice}
      onSignOut={signOut}
    />,
  );
}

beforeEach(() => {
  stubDialogs();
  saveProfile.mockReset().mockResolvedValue({ ok: true });
  saveNotification.mockReset().mockResolvedValue({ ok: true });
  saveVoice.mockReset().mockResolvedValue({ ok: true });
  previewVoice.mockReset().mockResolvedValue({ ok: true, text: "", generated: false });
  signOut.mockReset().mockResolvedValue(undefined);
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("settings (Screen 18)", () => {
  it("lets the profile and the notification choice lead the screen", () => {
    renderSettings();

    expect(
      screen.getByRole("heading", { name: "Your profile", level: 2 }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Notifications", level: 2 }),
    ).toBeInTheDocument();
    expect(screen.getByText("Defaults are shown. Saving creates your notification settings."))
      .toBeInTheDocument();

    const controls = screen.getByRole("region", { name: "Controls" });
    expect(within(controls).getByRole("link", { name: /Policy/ })).toHaveAttribute(
      "href",
      "/settings/policy",
    );
    expect(within(controls).getByRole("link", { name: /Connections/ })).toHaveAttribute(
      "href",
      "/settings/connections",
    );
    expect(within(controls).getByRole("link", { name: /Shadow memory/ })).toHaveAttribute(
      "href",
      "/settings/memory",
    );
  });

  it("separates the profile and notifications into their own cards", () => {
    renderSettings();

    const profileHeading = screen.getByRole("heading", {
      name: "Your profile",
      level: 2,
    });
    const notificationHeading = screen.getByRole("heading", {
      name: "Notifications",
      level: 2,
    });
    const profileCard = profileHeading.closest("section")?.parentElement;
    const notificationCard = notificationHeading.closest("section")?.parentElement;

    if (!(profileCard instanceof HTMLElement) || !(notificationCard instanceof HTMLElement)) {
      throw new Error("expected each focus to sit in its own card");
    }
    expect(profileCard).not.toBe(notificationCard);
    expect(profileCard.className).toContain("border-border");
    expect(notificationCard.className).toContain("border-border");
    expect(
      within(profileCard).getByRole("button", { name: "Save profile" }),
    ).toBeInTheDocument();
    expect(
      within(notificationCard).getByRole("button", { name: "Save notifications" }),
    ).toBeInTheDocument();
  });

  it("names the Stripe payment method on the Connections path", () => {
    renderSettings();

    expect(
      screen.getByText(
        "Connect the mail and calendar accounts and the Stripe payment method your shadow may act with.",
      ),
    ).toBeInTheDocument();
  });

  it("saves the trimmed display name and reports success", async () => {
    renderSettings();

    fireEvent.change(screen.getByLabelText("Display name"), {
      target: { value: "  Dana Whitfield  " },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save profile" }));

    await waitFor(() =>
      expect(saveProfile).toHaveBeenCalledWith({
        displayName: "Dana Whitfield",
        locale: "en-US",
        timeZone: "Europe/Berlin",
      }),
    );
    expect(await screen.findByText("Profile saved.")).toBeInTheDocument();
  });

  it("marks an empty display name and disables Save", () => {
    renderSettings();

    fireEvent.change(screen.getByLabelText("Display name"), {
      target: { value: "   " },
    });

    expect(screen.getByText("Enter the name friends should see.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save profile" })).toBeDisabled();
  });

  it("disables notification Save until the quiet pair is valid", () => {
    renderSettings();

    const save = screen.getByRole("button", { name: "Save notifications" });
    expect(save).toBeEnabled();

    fireEvent.change(screen.getByLabelText("Start"), { target: { value: "22:00" } });

    expect(screen.getAllByText("Enter both times, or leave both empty.").length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Save notifications" })).toBeDisabled();
  });

  it("saves the notification choice with its quiet window", async () => {
    renderSettings();

    fireEvent.click(screen.getByRole("radio", { name: "Email" }));
    fireEvent.change(screen.getByLabelText("Start"), { target: { value: "22:00" } });
    fireEvent.change(screen.getByLabelText("End"), { target: { value: "07:00" } });
    fireEvent.click(screen.getByRole("button", { name: "Save notifications" }));

    await waitFor(() =>
      expect(saveNotification).toHaveBeenCalledWith({
        digestHour: 9,
        channels: "email",
        quietStart: "22:00",
        quietEnd: "07:00",
      }),
    );
    expect(await screen.findByText("Notification settings saved.")).toBeInTheDocument();
  });

  it("keeps the cached values visible while offline and disables writes", async () => {
    renderSettings();

    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });
    window.dispatchEvent(new Event("offline"));

    expect(await screen.findByText("You're offline")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save profile" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Save notifications" })).toBeDisabled();
    expect(screen.getByLabelText("Display name")).toBeDisabled();
  });

  it("opens the privacy and data screen from Controls (Screen 24)", () => {
    renderSettings();

    const controls = screen.getByRole("region", { name: "Controls" });
    expect(within(controls).getByRole("link", { name: /Privacy and data/ })).toHaveAttribute(
      "href",
      "/settings/privacy",
    );
    expect(
      within(controls).getByText(
        "Request a copy of what Umbra keeps, or delete your account.",
      ),
    ).toBeInTheDocument();
  });
});
