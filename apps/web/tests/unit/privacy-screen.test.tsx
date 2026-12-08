import { act, fireEvent, render, screen, within } from "@testing-library/react";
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

const dispatch = vi.hoisted(() => vi.fn());

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch,
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

import PrivacyLoading from "../../app/(owner)/settings/privacy/loading";
import { PrivacyView } from "../../app/(owner)/settings/privacy/privacy-view";
import type { DeletionResult } from "../../app/(owner)/settings/privacy/privacy-actions";
import { stubDialogs } from "./dialog-polyfill";

const onDelete = vi.fn<() => Promise<DeletionResult>>();
const onEndSession = vi.fn<() => Promise<void>>();
const onSignIn = vi.fn<() => Promise<void>>();

function renderView(
  options: { loadFailed?: boolean; pendingDeletion?: boolean; sessionEnded?: boolean } = {},
) {
  return render(
    <PrivacyView
      onDelete={onDelete}
      onEndSession={onEndSession}
      onSignIn={onSignIn}
      {...options}
    />,
  );
}

function setOnline(value: boolean): void {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value,
  });
  window.dispatchEvent(new Event(value ? "online" : "offline"));
}

/** jsdom cannot open a mail client; stop the default action so a click stays a unit test. */
function preventAnchorNavigation(event: MouseEvent): void {
  if (event.target instanceof HTMLAnchorElement) event.preventDefault();
}

beforeEach(() => {
  stubDialogs();
  setOnline(true);
  dispatch.mockReset();
  onEndSession.mockReset().mockResolvedValue(undefined);
  onSignIn.mockReset().mockResolvedValue(undefined);
  onDelete.mockReset().mockResolvedValue({ ok: true, alreadyPending: false });
  document.addEventListener("click", preventAnchorNavigation);
});

afterEach(() => {
  document.removeEventListener("click", preventAnchorNavigation);
  vi.useRealTimers();
});

describe("privacy and data (Screen 24)", () => {
  it("leads with the deletion window and keeps both actions beneath it", () => {
    renderView();

    expect(
      screen.getByRole("heading", {
        name: "Your account data is removed within 30 days.",
      }),
    ).toBeInTheDocument();
    const sectionHeadings = screen
      .getAllByRole("heading", { level: 2 })
      .map((heading) => heading.textContent);
    expect(sectionHeadings).toEqual([
      "Your account data is removed within 30 days.",
      "Request a copy",
      "Delete account",
    ]);
    expect(
      screen.getByRole("link", { name: "Request a copy" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete account" })).toBeEnabled();
  });

  it("opens the privacy contact, names what to include, and emits EVT-033", async () => {
    renderView();

    const request = screen.getByRole("link", { name: "Request a copy" });
    expect(request).toHaveAttribute(
      "href",
      "mailto:support@umbra.app?subject=Data%20copy%20request",
    );

    fireEvent.click(request);

    expect(await screen.findByText("What to include")).toBeInTheDocument();
    expect(screen.getByText("We answer within 30 days.")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "support@umbra.app" }),
    ).toHaveAttribute("href", "mailto:support@umbra.app?subject=Data%20copy%20request");
    expect(dispatch).toHaveBeenCalledWith("data_copy_requested", {});
  });

  it("asks for one explicit confirmation before deleting and lets the owner cancel", () => {
    renderView();

    fireEvent.click(screen.getByRole("button", { name: "Delete account" }));
    const dialog = screen.getByRole("dialog", { name: "Delete your account?" });
    expect(within(dialog).getByText("What is removed")).toBeInTheDocument();
    expect(
      within(dialog).getByText("Your account and profile, including your photo."),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByText(
        "Reports you filed stay as safety cases without your name, email, or photo.",
      ),
    ).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));

    expect(screen.queryByRole("dialog", { name: "Delete your account?" })).toBeNull();
    expect(onDelete).not.toHaveBeenCalled();
  });

  it("locks both actions while the deletion request is in flight", async () => {
    let settle: (result: DeletionResult) => void = () => undefined;
    onDelete.mockReturnValue(
      new Promise<DeletionResult>((resolve) => {
        settle = resolve;
      }),
    );
    renderView();

    fireEvent.click(screen.getByRole("button", { name: "Delete account" }));
    const dialog = screen.getByRole("dialog", { name: "Delete your account?" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete my account" }));

    expect(within(dialog).getByRole("button", { name: "Deleting account" })).toBeDisabled();
    expect(within(dialog).getByRole("button", { name: "Cancel" })).toBeDisabled();

    await act(async () => {
      settle({ ok: true, alreadyPending: false });
    });
    expect(
      await screen.findByRole("heading", { name: "Your account is being deleted" }),
    ).toBeInTheDocument();
  });

  it("reports the accepted request and emits EVT-034", async () => {
    renderView();

    fireEvent.click(screen.getByRole("button", { name: "Delete account" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));

    expect(
      await screen.findByRole("heading", { name: "Your account is being deleted" }),
    ).toBeInTheDocument();
    expect(
      screen.getAllByText(/removed within 30 days/u).length,
    ).toBeGreaterThan(0);
    expect(dispatch).toHaveBeenCalledWith("account_deletion_requested", {});
    expect(onEndSession).not.toHaveBeenCalled();
  });

  it("ends the session once the pending notice has been shown", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    renderView();

    fireEvent.click(screen.getByRole("button", { name: "Delete account" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));

    expect(
      await screen.findByRole("heading", { name: "Your account is being deleted" }),
    ).toBeInTheDocument();
    expect(onEndSession).not.toHaveBeenCalled();

    await act(async () => {
      await vi.advanceTimersByTimeAsync(3200);
    });

    expect(onEndSession).toHaveBeenCalledTimes(1);
    vi.useRealTimers();
  });

  it("keeps the account and offers retry when deletion fails", async () => {
    onDelete.mockResolvedValue({ ok: false, code: "network" });
    renderView();

    fireEvent.click(screen.getByRole("button", { name: "Delete account" }));
    const dialog = screen.getByRole("dialog", { name: "Delete your account?" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete my account" }));

    expect(await screen.findByText("Your account could not be deleted.")).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Delete my account" }),
    ).toBeEnabled();
    expect(dispatch).not.toHaveBeenCalledWith("account_deletion_requested", {});
    expect(
      screen.getByRole("heading", {
        name: "Your account data is removed within 30 days.",
      }),
    ).toBeInTheDocument();
  });

  it("closes the confirmation and offers sign-in when the session ends", async () => {
    onDelete.mockResolvedValue({ ok: false, code: "unauthenticated" });
    renderView();

    fireEvent.click(screen.getByRole("button", { name: "Delete account" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete my account" }));

    expect(await screen.findByText("Your session ended.")).toBeInTheDocument();
    expect(screen.queryByRole("dialog", { name: "Delete your account?" })).toBeNull();
    expect(screen.getByRole("button", { name: "Sign in again" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete account" })).toBeDisabled();
    expect(dispatch).not.toHaveBeenCalledWith("account_deletion_requested", {});
  });

  it("renders the screen's own sign-in state when the session ended before the read", () => {
    renderView({ sessionEnded: true });

    expect(screen.getByText("Your session ended.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in again" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete account" })).toBeDisabled();
    expect(screen.getByRole("link", { name: "Request a copy" })).toBeInTheDocument();
  });

  it("keeps the copy path open and disables deletion while offline", async () => {
    renderView();
    setOnline(false);

    expect(await screen.findByText("You're offline")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete account" })).toBeDisabled();
    expect(screen.getByRole("link", { name: "Request a copy" })).toBeInTheDocument();
  });

  it("shows an inline retry and disables deletion when the account read fails", () => {
    renderView({ loadFailed: true });

    expect(screen.getByText("Your account could not load.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/settings/privacy",
    );
    expect(screen.getByRole("button", { name: "Delete account" })).toBeDisabled();
  });

  it("shows the pending notice when a surviving session opens a deleted account", () => {
    renderView({ pendingDeletion: true });

    expect(
      screen.getByRole("heading", { name: "Your account is being deleted" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Delete account" })).toBeNull();
    expect(
      screen.getByRole("button", { name: "Go to Welcome" }),
    ).toBeInTheDocument();
  });

  it("composes the loading state with the window and both actions disabled", () => {
    render(
      <PrivacyLoading />,
    );

    expect(screen.getByText("Loading privacy and data")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", {
        name: "Your account data is removed within 30 days.",
      }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Request a copy" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Delete account" })).toBeDisabled();
  });
});
