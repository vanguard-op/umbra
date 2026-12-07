import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ActionParametersView } from "../../../app/(owner)/activity/[actionId]/action-parameters";
import { VersionHistory } from "../../../app/(owner)/activity/[actionId]/version-history";
import { actionVersion } from "../activity-fixtures";

describe("Action Detail parameters (Screen 16, FEAT-006)", () => {
  it("renders the messaging plan", () => {
    render(
      <ActionParametersView
        parameters={{
          recipient: "ravi@example.com",
          subject: "Dinner on Saturday",
          body: "Ten at the Corner Table works for me.",
        }}
        locale="en-US"
        timeZone="Etc/UTC"
      />,
    );

    expect(screen.getByText("Recipient")).toBeInTheDocument();
    expect(screen.getByText("ravi@example.com")).toBeInTheDocument();
    expect(screen.getByText("Subject")).toBeInTheDocument();
    expect(screen.getByText("Dinner on Saturday")).toBeInTheDocument();
    expect(
      screen.getByText("Ten at the Corner Table works for me."),
    ).toBeInTheDocument();
  });

  it("renders the scheduling plan with its times, participants, and location", () => {
    render(
      <ActionParametersView
        parameters={{
          title: "Dinner at the Corner Table",
          startsAt: "2026-12-06T18:00:00.000Z",
          endsAt: "2026-12-06T20:00:00.000Z",
          participants: ["ravi@example.com", "dana@example.com"],
          location: "The Corner Table",
        }}
        locale="en-US"
        timeZone="Etc/UTC"
      />,
    );

    expect(screen.getByText("Dinner at the Corner Table")).toBeInTheDocument();
    expect(screen.getByText("Dec 6, 2026, 6:00 PM")).toBeInTheDocument();
    expect(screen.getByText("Dec 6, 2026, 8:00 PM")).toBeInTheDocument();
    expect(
      screen.getByText("ravi@example.com, dana@example.com"),
    ).toBeInTheDocument();
    expect(screen.getByText("The Corner Table")).toBeInTheDocument();
  });

  it("renders the purchase merchant and the amount in the plan's currency", () => {
    render(
      <ActionParametersView
        parameters={{ merchant: "Café Lumen", amountCents: 2_450, currency: "EUR" }}
        locale="en-US"
        timeZone="Etc/UTC"
      />,
    );

    expect(screen.getByText("Merchant")).toBeInTheDocument();
    expect(screen.getByText("Café Lumen")).toBeInTheDocument();
    expect(screen.getByText("€24.50")).toBeInTheDocument();
  });

  it("renders the data-share recipient, data, and purpose", () => {
    render(
      <ActionParametersView
        parameters={{
          recipient: "ravi@example.com",
          dataDescription: "The trip dates and the hotel confirmation.",
          purpose: "So the transfer can be arranged.",
        }}
        locale="en-US"
        timeZone="Etc/UTC"
      />,
    );

    expect(screen.getByText("ravi@example.com")).toBeInTheDocument();
    expect(
      screen.getByText("The trip dates and the hotel confirmation."),
    ).toBeInTheDocument();
    expect(screen.getByText("So the transfer can be arranged.")).toBeInTheDocument();
  });
});

describe("Action Detail version history (Screen 16, FEAT-008)", () => {
  it("shows the proposed and approved versions with their times and amounts", () => {
    render(
      <VersionHistory
        versions={[
          actionVersion({
            versionNumber: 1,
            source: "proposed",
            description: "Book the corner table for four.",
            costCents: 1_200,
            createdAt: "2026-12-06T08:00:00.000Z",
          }),
          actionVersion({
            versionNumber: 2,
            source: "approved",
            description: "Book the corner table for six.",
            parameters: {
              merchant: "The Corner Table",
              amountCents: 1_800,
              currency: "USD",
            },
            costCents: 1_800,
            createdAt: "2026-12-06T08:30:00.000Z",
          }),
        ]}
        locale="en-US"
        timeZone="Etc/UTC"
      />,
    );

    expect(
      screen.getByRole("heading", { name: "Version history" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Proposed")).toBeInTheDocument();
    expect(screen.getByText("Approved")).toBeInTheDocument();
    expect(screen.getByText("Book the corner table for four.")).toBeInTheDocument();
    expect(screen.getByText("Book the corner table for six.")).toBeInTheDocument();
    expect(screen.getByText("$12.00")).toBeInTheDocument();
    expect(screen.getByText("$18.00")).toBeInTheDocument();
    expect(
      screen.getByText("Recorded Dec 6, 2026, 8:00 AM"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Recorded Dec 6, 2026, 8:30 AM"),
    ).toBeInTheDocument();
  });

  it("stays out of the screen when the owner never edited the plan", () => {
    const { container } = render(
      <VersionHistory
        versions={[actionVersion()]}
        locale="en-US"
        timeZone="Etc/UTC"
      />,
    );

    expect(container).toBeEmptyDOMElement();
  });
});
