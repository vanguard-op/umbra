import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...rest
  }: { href: string; children: ReactNode } & Record<string, unknown>) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const refresh = vi.hoisted(() => vi.fn());
const dispatch = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh }),
}));

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch,
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

import { ConnectionsView } from "../../app/(owner)/settings/connections/connections-view";
import { providerCardsFor } from "../../app/(owner)/settings/connections/format";
import type { components } from "../../lib/api/schema";
import { stubDialogs } from "./dialog-polyfill";

type ConnectionView = components["schemas"]["ConnectionView"];

function connection(overrides: Partial<ConnectionView> = {}): ConnectionView {
  return {
    id: "connection-1",
    userId: "user-owner",
    provider: "google",
    scopes: "https://www.googleapis.com/auth/calendar.events",
    status: "active",
    connectedAt: "2026-12-01T09:00:00.000Z",
    ...overrides,
  };
}

const onStart = vi.fn();
const onRevoke = vi.fn();

function renderView(options: {
  readonly connections?: readonly ConnectionView[];
  readonly count?: number;
} = {}) {
  const connections = options.connections ?? [connection()];
  return render(
    <ConnectionsView
      cards={providerCardsFor(connections, "en-US", "Etc/UTC")}
      connectionsCount={options.count ?? connections.length}
      onStart={onStart}
      onRevoke={onRevoke}
    />,
  );
}

function setOnline(value: boolean): void {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value,
  });
}

beforeEach(() => {
  stubDialogs();
  setOnline(true);
  onStart.mockReset().mockResolvedValue({
    ok: true,
    authorizationUrl: "https://consent.example/abc",
  });
  onRevoke.mockReset().mockResolvedValue({ ok: true });
  refresh.mockReset();
  dispatch.mockReset();
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("ConnectionsView (Screen 14)", () => {
  it("shows each provider with its grant status and scopes", () => {
    renderView();

    expect(screen.getByRole("heading", { name: "Google" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Microsoft" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Stripe" })).toBeInTheDocument();
    expect(screen.getByText("Connected")).toBeInTheDocument();
    expect(screen.getAllByText("Not connected")).toHaveLength(2);
    expect(screen.getByText("Calendar: read and create events")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Connect" })[0]).toBeEnabled();
    expect(screen.getByRole("button", { name: "Disconnect" })).toBeEnabled();
  });

  it("starts the consent flow and opens the returned authorization URL", async () => {
    const open = vi.spyOn(window, "open").mockImplementation(() => window);
    renderView();

    fireEvent.click(screen.getAllByRole("button", { name: "Connect" })[0]!);

    await waitFor(() =>
      expect(onStart).toHaveBeenCalledWith({ provider: "microsoft" }),
    );
    expect(open).toHaveBeenCalledWith("https://consent.example/abc", "_blank");
  });

  it("keeps a direct consent link when the browser blocks the window", async () => {
    vi.spyOn(window, "open").mockReturnValue(null);
    renderView();

    fireEvent.click(screen.getAllByRole("button", { name: "Connect" })[0]!);

    expect(
      await screen.findByText("Your browser blocked the consent window."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open the consent page" })).toHaveAttribute(
      "href",
      "https://consent.example/abc",
    );
  });

  it("confirms a disconnect, revokes the grant, and announces it", async () => {
    renderView();

    fireEvent.click(screen.getByRole("button", { name: "Disconnect" }));
    const dialog = await screen.findByRole("dialog");
    expect(
      within(dialog).getByRole("heading", { name: "Disconnect Google?" }),
    ).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Disconnect" }));

    await waitFor(() =>
      expect(onRevoke).toHaveBeenCalledWith({ connectionId: "connection-1" }),
    );
    expect(await screen.findByText("Google disconnected.")).toBeInTheDocument();
    expect(refresh).toHaveBeenCalled();
    expect(dispatch).toHaveBeenCalledWith("connection_revoked", {
      provider: "google",
    });
  });

  it("shows Reconnect and the last good time when the grant expired", () => {
    renderView({
      connections: [connection({ status: "error" })],
    });

    expect(screen.getByText("Reconnect needed")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reconnect" })).toBeEnabled();
    expect(screen.getByText(/reconnect to let your shadow act/i)).toBeInTheDocument();
    expect(screen.getByText(/Connected Dec 1, 2026/)).toBeInTheDocument();
  });

  it("shows the empty state when no grant exists", () => {
    renderView({ connections: [], count: 0 });

    expect(
      screen.getByRole("heading", { name: "No account is connected yet." }),
    ).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Connect" })).toHaveLength(3);
  });

  it("keeps the grants visible but disables writes while offline", () => {
    setOnline(false);
    renderView();

    expect(screen.getByText("You're offline")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Connect" })[0]).toBeDisabled();
    expect(screen.getByRole("button", { name: "Disconnect" })).toBeDisabled();
  });
});
