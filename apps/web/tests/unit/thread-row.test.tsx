import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { AnchorHTMLAttributes, ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";

import type { TelemetryEvent } from "@umbra/core";

import { ThreadRow } from "../../app/(owner)/home/thread-row";
import { TelemetryProvider } from "../../lib/telemetry";
import type { WebTelemetryTransport } from "../../lib/telemetry/transport";

vi.mock("next/link", () => ({
  default: ({
    children,
    ...rest
  }: AnchorHTMLAttributes<HTMLAnchorElement> & { children: ReactNode }) => (
    <a {...rest}>{children}</a>
  ),
}));

function setup(kind: "shadow_shadow" | "owner_shadow") {
  const events: TelemetryEvent[] = [];
  const transport: WebTelemetryTransport = {
    send(event) {
      events.push(event);
    },
    sendError() {},
  };

  render(
    <TelemetryProvider consent transport={transport}>
      <ul>
        <ThreadRow
          href="/threads/thread-1"
          kind={kind}
          status="active"
          name="Ravi Menon"
          preview="Saturday at ten works."
          when="2 hours ago"
          whenIso="2026-12-05T10:00:00.000Z"
          waitingForOwner={false}
          nextAction="In progress"
          openLabel="Open conversation with Ravi Menon"
        />
      </ul>
    </TelemetryProvider>,
  );

  return { events };
}

describe("ThreadRow", () => {
  it("reports thread_opened with the thread kind before the owner opens it", async () => {
    const { events } = setup("owner_shadow");

    // jsdom has no navigation; cancel the anchor's default so the click only exercises EVT-009.
    const cancelNavigation = (event: Event) => event.preventDefault();
    document.addEventListener("click", cancelNavigation, { capture: true, once: true });
    fireEvent.click(screen.getByRole("link", { name: "Open conversation with Ravi Menon" }));

    await waitFor(() => expect(events).toHaveLength(1));
    expect(events[0]?.name).toBe("thread_opened");
    expect(events[0]?.payload).toEqual({ kind: "owner_shadow" });
  });
});
