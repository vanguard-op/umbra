import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ThreadVoiceIndicator } from "../../app/(owner)/threads/[threadId]/thread-voice";

// Screen 8 -> Voice indicator (FEAT-013).
describe("thread voice indicator", () => {
  it("names the shadow voice when no override is set", () => {
    render(<ThreadVoiceIndicator voice={{ tone: "warm", overrideTone: null }} friendName="Mira Chen" />);

    expect(
      screen.getByRole("region", { name: "Voice in use" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Your shadow replies here in a warm voice."),
    ).toBeInTheDocument();
  });

  it("names the friend override and states that it is set for this friend", () => {
    render(
      <ThreadVoiceIndicator voice={{ tone: "plain", overrideTone: "formal" }} friendName="Mira Chen" />,
    );

    expect(
      screen.getByText(
        "This conversation uses the formal voice you set for Mira Chen. Every other friend keeps your plain voice.",
      ),
    ).toBeInTheDocument();
  });
});