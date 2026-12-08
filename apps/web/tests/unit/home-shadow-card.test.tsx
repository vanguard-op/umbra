import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";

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

vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh: vi.fn() }),
}));

import { ShadowCard, type ShadowCardView } from "../../app/(owner)/home/shadow-card";

const START = async () => ({ status: "idle" as const, message: "" });

function card(overrides: Partial<ShadowCardView> = {}): ShadowCardView {
  return {
    shadowName: "Umbra",
    threadHref: "/threads/thread-shadow",
    proposal: null,
    ...overrides,
  };
}

describe("Your shadow card (Screen 6 → Your shadow card; Flow 7)", () => {
  it("offers a start when no owner-shadow conversation exists", () => {
    render(<ShadowCard card={card({ threadHref: null })} onStart={START} />);

    expect(screen.getByRole("heading", { name: "Umbra" })).toBeInTheDocument();
    expect(
      screen.getByText(/it keeps it in one conversation that is just yours/),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Start a conversation" }),
    ).toBeInTheDocument();
  });

  it("opens the conversation when it already exists and nothing waits", () => {
    render(<ShadowCard card={card()} onStart={START} />);

    expect(
      screen.getByRole("link", { name: "Open your conversation" }),
    ).toHaveAttribute("href", "/threads/thread-shadow");
    expect(screen.queryByRole("button", { name: "Start a conversation" })).toBeNull();
  });

  it("names a proposed memory and opens the conversation at the proposal", () => {
    render(
      <ShadowCard
        card={card({
          proposal: {
            id: "memory-1",
            kindLabel: "Preference",
            statement: "Does not take meetings before ten.",
            href: "/threads/thread-shadow#memory-proposal-memory-1",
          },
        })}
        onStart={START}
      />,
    );

    expect(screen.getByText("Preference")).toBeInTheDocument();
    expect(screen.getByText("Does not take meetings before ten.")).toBeInTheDocument();
    expect(
      screen.getByText("Umbra proposed this to keep."),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Review the memory" }),
    ).toHaveAttribute(
      "href",
      "/threads/thread-shadow#memory-proposal-memory-1",
    );
  });

  it("keeps the start button usable and explains a failed open", async () => {
    const fail = vi.fn().mockResolvedValue({
      status: "failed",
      message: "The conversation could not open. Check your connection and try again.",
    });
    render(<ShadowCard card={card({ threadHref: null })} onStart={fail} />);

    fireEvent.click(screen.getByRole("button", { name: "Start a conversation" }));

    await waitFor(() => expect(fail).toHaveBeenCalled());
    expect(
      await screen.findByText(
        "The conversation could not open. Check your connection and try again.",
      ),
    ).toBeInTheDocument();
  });
});
