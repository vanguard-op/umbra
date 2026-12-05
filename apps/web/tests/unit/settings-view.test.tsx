import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  updateProfileAction: vi.fn(),
  signOutAction: vi.fn(),
  deleteAccountAction: vi.fn(),
  dispatch: vi.fn(),
  setConsent: vi.fn(),
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push, refresh: mocks.refresh }),
  usePathname: () => "/settings",
}));

vi.mock("../../app/(owner)/settings/account-actions", () => ({
  updateProfileAction: mocks.updateProfileAction,
  signOutAction: mocks.signOutAction,
  deleteAccountAction: mocks.deleteAccountAction,
}));

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch: mocks.dispatch,
    setConsent: mocks.setConsent,
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

import { SettingsView } from "../../app/(owner)/settings/settings-view";
import { userView } from "./settings-fixtures";

const ZONES = ["Etc/UTC", "Europe/Berlin", "America/New_York"];

beforeEach(() => {
  mocks.updateProfileAction.mockReset().mockResolvedValue({ ok: true });
  mocks.deleteAccountAction.mockReset().mockResolvedValue({ ok: true });
  mocks.signOutAction.mockReset();
  mocks.dispatch.mockReset();
  mocks.setConsent.mockReset();
  mocks.push.mockReset();
  mocks.refresh.mockReset();
  window.localStorage.clear();
});

describe("SettingsView", () => {
  it("keeps Save disabled until the display name is present", () => {
    render(
      <SettingsView user={userView()} failed={false} timeZones={ZONES} />,
    );

    const name = screen.getByLabelText("Display name");
    fireEvent.change(name, { target: { value: "" } });

    expect(screen.getByText("Enter the name friends should see.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Save profile" })).toBeDisabled();
  });

  it("saves the profile with the chosen locale and zone", async () => {
    render(
      <SettingsView user={userView()} failed={false} timeZones={ZONES} />,
    );

    fireEvent.change(screen.getByLabelText("Display name"), {
      target: { value: "Dana W." },
    });
    fireEvent.change(screen.getByLabelText("Language"), {
      target: { value: "en-GB" },
    });
    fireEvent.change(screen.getByLabelText("Time zone"), {
      target: { value: "America/New_York" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save profile" }));

    await waitFor(() =>
      expect(mocks.updateProfileAction).toHaveBeenCalledWith({
        displayName: "Dana W.",
        locale: "en-GB",
        timeZone: "America/New_York",
      }),
    );
    expect(await screen.findByText("Profile saved.")).toBeVisible();
    expect(mocks.refresh).toHaveBeenCalled();
  });

  it("keeps the entered values and offers a retry when the save fails", async () => {
    mocks.updateProfileAction.mockResolvedValue({ ok: false, code: "server_error" });
    render(
      <SettingsView user={userView()} failed={false} timeZones={ZONES} />,
    );

    fireEvent.change(screen.getByLabelText("Display name"), {
      target: { value: "Dana W." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save profile" }));

    expect(await screen.findByText("Your profile could not be saved.")).toBeVisible();
    expect(screen.getByLabelText("Display name")).toHaveValue("Dana W.");
    expect(screen.getByRole("button", { name: "Try again" })).toBeVisible();
  });

  it("applies the stored analytics preference and saves a change", async () => {
    window.localStorage.setItem("umbra.analytics_consent", "accepted");
    render(
      <SettingsView user={userView()} failed={false} timeZones={ZONES} />,
    );

    await waitFor(() => expect(mocks.setConsent).toHaveBeenCalledWith(true));
    const toggle = screen.getByRole("checkbox", {
      name: /Share anonymous product analytics/,
    });
    expect(toggle).toBeChecked();

    fireEvent.click(toggle);

    expect(mocks.setConsent).toHaveBeenLastCalledWith(false);
    expect(window.localStorage.getItem("umbra.analytics_consent")).toBe("declined");
    expect(
      screen.getByText("Analytics preference saved for this browser."),
    ).toBeVisible();
  });

  it("confirms account deletion before calling the action", async () => {
    render(
      <SettingsView user={userView()} failed={false} timeZones={ZONES} />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));
    expect(screen.getByText("Delete your account?")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Delete account" }));

    await waitFor(() => expect(mocks.deleteAccountAction).toHaveBeenCalled());
  });

  it("shows the read error without composing the profile", () => {
    render(<SettingsView failed timeZones={ZONES} />);

    expect(screen.getByText("Settings could not load.")).toBeVisible();
    expect(screen.queryByLabelText("Display name")).toBeNull();
  });
});
