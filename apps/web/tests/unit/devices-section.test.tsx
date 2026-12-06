import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DevicesSection } from "../../app/(owner)/settings/devices-section";
import type { components } from "../../lib/api/schema";

import { stubDialogs } from "./dialog-polyfill";

type Passkey = components["schemas"]["PasskeyCredentialView"];

const navigation = vi.hoisted(() => ({ push: vi.fn(), refresh: vi.fn() }));
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

function passkey(
  id: string,
  overrides: Partial<Passkey> = {},
): Passkey {
  return {
    id,
    transports: "internal",
    createdAt: "2026-12-01T09:00:00.000Z",
    lastUsedAt: "2026-12-03T09:00:00.000Z",
    ...overrides,
  };
}

const remove = vi.fn();

function renderDevices(
  devices: readonly Passkey[],
  options: { loadFailed?: boolean } = {},
) {
  return render(
    <DevicesSection
      devices={devices}
      locale="en-US"
      timeZone="UTC"
      loadFailed={options.loadFailed}
      onRemove={remove}
    />,
  );
}

beforeEach(() => {
  stubDialogs();
  navigation.refresh.mockReset();
  remove.mockReset().mockResolvedValue({ ok: true });
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("settings devices (Screen 18)", () => {
  it("lists transports and the last-used time, or the registration time when never used", () => {
    renderDevices([
      passkey("passkey-1", { transports: "internal usb" }),
      passkey("passkey-2", {
        transports: "nfc",
        createdAt: "2026-12-02T09:00:00.000Z",
        lastUsedAt: "2026-12-02T09:00:00.000Z",
      }),
    ]);

    expect(
      screen.getByRole("heading", { name: "Devices", level: 2 }),
    ).toBeInTheDocument();
    expect(screen.getByText("This device, Security key")).toBeInTheDocument();
    expect(screen.getByText(/Last used Dec 3, 2026/)).toBeInTheDocument();
    expect(screen.getByText("Phone or tag")).toBeInTheDocument();
    expect(
      screen.getByText(/Registered Dec 2, 2026, .*not used yet/),
    ).toBeInTheDocument();
  });

  it("explains that sign-in falls back to an email code when no device exists", () => {
    renderDevices([]);

    expect(
      screen.getByText(
        "No device is registered. Sign-in uses a one-time email code.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Remove / })).not.toBeInTheDocument();
  });

  it("composes the load error with a retry that refreshes the server read", () => {
    renderDevices([], { loadFailed: true });

    expect(screen.getByText("Devices could not load.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(navigation.refresh).toHaveBeenCalledTimes(1);
  });

  it("keeps the list readable but disables removal while offline", async () => {
    renderDevices([passkey("passkey-1")]);

    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });
    window.dispatchEvent(new Event("offline"));

    expect(
      await screen.findByText("Removing a device waits until you reconnect."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^Remove / })).toBeDisabled();
  });

  it("confirms removal and announces the result", async () => {
    renderDevices([passkey("passkey-1")]);

    fireEvent.click(
      screen.getByRole("button", { name: /Remove This device/ }),
    );
    const dialog = screen.getByRole("dialog", { name: "Remove this device?" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Remove device" }));

    await waitFor(() => expect(remove).toHaveBeenCalledWith("passkey-1"));
    expect(await screen.findByText("Device removed.")).toBeInTheDocument();
    expect(navigation.refresh).toHaveBeenCalled();
  });

  it("surfaces a refused removal instead of forcing the delete", async () => {
    remove.mockResolvedValue({ ok: false, code: "forbidden" });
    renderDevices([passkey("passkey-1")]);

    fireEvent.click(
      screen.getByRole("button", { name: /Remove This device/ }),
    );
    const dialog = screen.getByRole("dialog", { name: "Remove this device?" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Remove device" }));

    expect(
      await screen.findByText(
        "This device can't be removed. Your account needs another way to sign in.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("dialog", { name: "Remove this device?" })).toBeInTheDocument();
    expect(navigation.refresh).not.toHaveBeenCalled();
  });
});
