import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { RequestsView } from "../../app/(owner)/friends/requests/requests-view";
import type { RequestsViewProps } from "../../app/(owner)/friends/requests/requests-view";
import { friendshipItem } from "./friends-fixtures";

const actions = vi.hoisted(() => ({
  decideFriendshipAction: vi.fn(),
}));

const navigation = vi.hoisted(() => ({
  refresh: vi.fn(),
}));

vi.mock("../../app/(owner)/friends/actions", () => actions);
vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh: navigation.refresh }),
}));

function renderRequests(overrides: Partial<RequestsViewProps> = {}) {
  return render(
    <RequestsView
      currentUserId="me"
      pending={[]}
      error={false}
      inviteOutcome={null}
      {...overrides}
    />,
  );
}

beforeEach(() => {
  actions.decideFriendshipAction.mockReset();
  actions.decideFriendshipAction.mockResolvedValue({ ok: true });
  navigation.refresh.mockReset();
});

afterEach(() => {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("RequestsView", () => {
  it("starts the consent choice on one-time consent", () => {
    renderRequests({
      pending: [
        friendshipItem("friendship-1", {
          requesterId: "them",
          addresseeId: "me",
          status: "pending",
          name: "Jonas Weber",
        }),
      ],
    });

    expect(
      screen.getByRole("heading", { level: 3, name: "Jonas Weber wants to connect." }),
    ).toBeVisible();
    expect(screen.getByRole("radio", { name: /Just this once/ })).toBeChecked();
    expect(screen.getByRole("button", { name: "Accept with one conversation" })).toBeVisible();
  });

  it("accepts with the chosen scope and refreshes the list", async () => {
    renderRequests({
      pending: [
        friendshipItem("friendship-1", {
          requesterId: "them",
          addresseeId: "me",
          status: "pending",
        }),
      ],
    });

    fireEvent.click(screen.getByRole("button", { name: "Accept with one conversation" }));

    await waitFor(() => {
      expect(actions.decideFriendshipAction).toHaveBeenCalledWith({
        friendshipId: "friendship-1",
        accept: true,
        shadowConsent: "one_time",
      });
    });
    await waitFor(() => expect(navigation.refresh).toHaveBeenCalled());
  });

  it("carries a changed consent scope into the decision", async () => {
    renderRequests({
      pending: [
        friendshipItem("friendship-1", {
          requesterId: "them",
          addresseeId: "me",
          status: "pending",
        }),
      ],
    });

    fireEvent.click(screen.getByRole("radio", { name: /Until I withdraw/ }));
    fireEvent.click(screen.getByRole("button", { name: "Accept with ongoing contact" }));

    await waitFor(() => {
      expect(actions.decideFriendshipAction).toHaveBeenCalledWith({
        friendshipId: "friendship-1",
        accept: true,
        shadowConsent: "persistent",
      });
    });
  });

  it("declines without sending a reason", async () => {
    renderRequests({
      pending: [
        friendshipItem("friendship-1", {
          requesterId: "them",
          addresseeId: "me",
          status: "pending",
        }),
      ],
    });

    fireEvent.click(screen.getByRole("button", { name: "Decline" }));

    await waitFor(() => {
      expect(actions.decideFriendshipAction).toHaveBeenCalledWith({
        friendshipId: "friendship-1",
        accept: false,
        shadowConsent: "one_time",
      });
    });
  });

  it("shows an outgoing request as waiting with no decision controls", () => {
    renderRequests({
      pending: [
        friendshipItem("friendship-1", {
          requesterId: "me",
          addresseeId: "them",
          status: "pending",
          name: "Mira Chen",
        }),
      ],
    });

    expect(screen.getByRole("heading", { level: 3, name: "Waiting for Mira Chen." })).toBeVisible();
    expect(screen.queryByRole("button", { name: /Accept/ })).toBeNull();
    expect(screen.queryByRole("button", { name: "Decline" })).toBeNull();
  });

  it("shows the calm empty state with a way back to Friends", () => {
    renderRequests();

    expect(screen.getByRole("heading", { level: 2, name: "No requests waiting." })).toBeVisible();
    const backLinks = screen.getAllByRole("link", { name: "Back to friends" });
    expect(backLinks.length).toBeGreaterThan(0);
    for (const link of backLinks) {
      expect(link).toHaveAttribute("href", "/friends");
    }
  });

  it("confirms an invitation that the consent route resolved", () => {
    renderRequests({ inviteOutcome: "resolved" });

    expect(screen.getByRole("status")).toHaveTextContent("You're connected.");
    expect(screen.getByRole("link", { name: "See your friends" })).toHaveAttribute(
      "href",
      "/friends",
    );
  });

  it("confirms a declined invitation without exposing a reason", () => {
    renderRequests({ inviteOutcome: "declined" });

    expect(screen.getByRole("status")).toHaveTextContent("Request closed.");
  });

  it("renders the load failure with an inline retry", () => {
    renderRequests({ error: true });

    expect(screen.getByRole("alert")).toHaveTextContent("Requests could not load.");
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/friends/requests",
    );
  });

  it("opens the consent details disclosure", async () => {
    renderRequests({
      pending: [
        friendshipItem("friendship-1", {
          requesterId: "them",
          addresseeId: "me",
          status: "pending",
        }),
      ],
    });

    fireEvent.click(screen.getByRole("button", { name: "What this allows" }));

    await waitFor(() => {
      expect(screen.getByRole("dialog")).toHaveAttribute("open");
    });
    expect(screen.getByRole("dialog")).toHaveTextContent("What shadow contact allows");
    expect(screen.getByRole("dialog")).toHaveTextContent("How to stop it");
  });

  it("disables the decision while offline", () => {
    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });

    renderRequests({
      pending: [
        friendshipItem("friendship-1", {
          requesterId: "them",
          addresseeId: "me",
          status: "pending",
        }),
      ],
    });

    expect(screen.getByRole("button", { name: "Accept with one conversation" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Decline" })).toBeDisabled();
    expect(screen.getByText("You're offline")).toBeVisible();
  });
});
