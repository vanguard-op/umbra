import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { TelemetryEvent } from "@umbra/core";

import { TelemetryProvider, useTelemetry } from "../../lib/telemetry/provider";
import type {
  ClientErrorReport,
  WebTelemetryTransport,
} from "../../lib/telemetry/transport";

function Probe() {
  const telemetry = useTelemetry();
  return (
    <div>
      <button type="button" onClick={() => telemetry.setConsent(true)}>
        consent
      </button>
      <button
        type="button"
        onClick={() => telemetry.dispatch("thread_opened", { kind: "owner_shadow" })}
      >
        dispatch
      </button>
      <button type="button" onClick={() => telemetry.identify({ user_id: "user-2" })}>
        identify
      </button>
      <button
        type="button"
        onClick={() =>
          telemetry.reportError(new Error("boom"), { route: "/home", correlationId: "corr-1" })
        }
      >
        error
      </button>
    </div>
  );
}

function setup() {
  const events: TelemetryEvent[] = [];
  const errors: ClientErrorReport[] = [];
  const transport: WebTelemetryTransport = {
    send(event) {
      events.push(event);
    },
    sendError(report) {
      errors.push(report);
    },
  };
  render(
    <TelemetryProvider transport={transport} release="test-release" identity={{ user_id: "user-1" }}>
      <Probe />
    </TelemetryProvider>,
  );
  return { events, errors };
}

describe("TelemetryProvider", () => {
  it("suppresses product events until consent is accepted", async () => {
    const { events } = setup();

    fireEvent.click(screen.getByRole("button", { name: "dispatch" }));
    expect(events).toHaveLength(0);

    fireEvent.click(screen.getByRole("button", { name: "consent" }));
    fireEvent.click(screen.getByRole("button", { name: "dispatch" }));

    await waitFor(() => expect(events).toHaveLength(1));
    const event = events[0];
    expect(event?.name).toBe("thread_opened");
    expect(event?.platform).toBe("web");
    expect(event?.user_id).toBe("user-1");
    expect(event?.app_version).toBe("test-release");
    expect(event?.payload).toEqual({ kind: "owner_shadow" });
  });

  it("never places free text or identity in the envelope", async () => {
    const { events } = setup();

    fireEvent.click(screen.getByRole("button", { name: "consent" }));
    fireEvent.click(screen.getByRole("button", { name: "dispatch" }));

    await waitFor(() => expect(events).toHaveLength(1));
    const serialised = JSON.stringify(events[0]);
    expect(serialised).not.toContain("Dana");
    expect(serialised).not.toContain("@");
  });

  it("updates the pseudonymous identifier on identify", async () => {
    const { events } = setup();

    fireEvent.click(screen.getByRole("button", { name: "consent" }));
    fireEvent.click(screen.getByRole("button", { name: "identify" }));
    fireEvent.click(screen.getByRole("button", { name: "dispatch" }));

    await waitFor(() => expect(events).toHaveLength(1));
    expect(events[0]?.user_id).toBe("user-2");
  });

  it("reports a client error with its route and correlation id", () => {
    const { errors } = setup();

    fireEvent.click(screen.getByRole("button", { name: "error" }));

    expect(errors).toHaveLength(1);
    expect(errors[0]?.kind).toBe("client_error");
    expect(errors[0]?.route).toBe("/home");
    expect(errors[0]?.correlation_id).toBe("corr-1");
    expect(errors[0]?.release).toBe("test-release");
    expect(errors[0]?.stack).toContain("at ");
    expect(errors[0]?.stack).not.toContain("boom");
  });

  it("throws when a client hook is used outside the provider", () => {
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => undefined);

    function Orphan() {
      useTelemetry();
      return null;
    }

    expect(() => render(<Orphan />)).toThrow("TelemetryProvider");
    consoleError.mockRestore();
  });
});
