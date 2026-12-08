import { describe, expect, it } from "vitest";

import {
  createTelemetryDispatcher,
  type EventName,
  type EventPayloads,
  type TelemetryContext,
} from "@umbra/core";

import { createWebTelemetryTransport } from "../../lib/telemetry/transport";

// analytics.md EVT-033 through EVT-038 as the owner web client emits them.
const context: TelemetryContext = {
  user_id: "user_opaque_1",
  anonymous_id: "anon_1",
  session_id: "session_1",
  platform: "web",
  app_version: "0.1.0",
  locale: "en-US",
};

const events: Array<[EventName, EventPayloads[EventName]]> = [
  ["data_copy_requested", {}],
  ["account_deletion_requested", {}],
  ["thread_paused", { cause: "owner" }],
  ["thread_resumed", { cause: "safety" }],
  ["friendship_revoked", {}],
  ["voice_updated", { scope: "friendship", tone: "warm" }],
];

function webDispatcher() {
  const sent: string[] = [];
  const dispatcher = createTelemetryDispatcher({
    transport: createWebTelemetryTransport("https://analytics.test", (_url, body) => {
      sent.push(body);
      return true;
    }),
    clock: () => new Date("2026-01-02T03:04:05.678Z"),
    idFactory: () => "evt_1",
    consent: true,
  });
  return { dispatcher, sent };
}

describe("web telemetry catalog", () => {
  it("accepts EVT-033 through EVT-038 with their declared keys", async () => {
    const { dispatcher, sent } = webDispatcher();

    for (const [name, payload] of events) {
      const result = dispatcher.dispatch(name, payload, context);
      expect(result.status, `${name} was rejected`).toBe("queued");
    }
    await dispatcher.flush();

    expect(sent.map((body) => JSON.parse(body).name)).toEqual(
      events.map(([name]) => name),
    );
  });

  it("rejects a 033-038 payload whose keys drift", () => {
    const { dispatcher } = webDispatcher();
    const drifted: Array<[EventName, unknown]> = [
      ["data_copy_requested", { cause: "owner" }],
      ["thread_paused", {}],
      ["thread_resumed", { cause: "owner", tone: "warm" }],
      ["friendship_revoked", { cause: "owner" }],
      ["voice_updated", { scope: "friendship" }],
    ];

    for (const [name, payload] of drifted) {
      const result = dispatcher.dispatch(
        name,
        payload as EventPayloads[EventName],
        context,
      );
      expect(result, `${name} accepted a drifted payload`).toMatchObject({
        status: "rejected",
        reason: "invalid_payload",
      });
    }
  });
});
