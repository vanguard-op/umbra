import { describe, expect, it, vi } from "vitest";
// Analytics governance and NFR-037: schema rejection, consent suppression, PII rejection, delivery.
import {
  createTelemetryDispatcher,
  type DispatchResult,
  type TelemetryContext,
  type TelemetryEvent,
  type TelemetryTransport,
} from "../../src/telemetry/index.js";
import type { EventName, EventPayloads } from "../../src/telemetry/events.js";

const context: TelemetryContext = {
  user_id: "user_opaque_1",
  anonymous_id: "anon_1",
  session_id: "session_1",
  platform: "web",
  app_version: "0.1.0",
  locale: "en-US",
};

function harness(
  options: { consent?: boolean; send?: (event: TelemetryEvent) => Promise<void> } = {},
) {
  const sent: TelemetryEvent[] = [];
  const send = vi.fn(
    options.send ??
      (async (event: TelemetryEvent) => {
        sent.push(event);
      }),
  );
  const transport: TelemetryTransport = { send };
  const dispatcher = createTelemetryDispatcher({
    transport,
    clock: () => new Date("2026-01-02T03:04:05.678Z"),
    idFactory: () => `evt_${send.mock.calls.length + 1}`,
    consent: options.consent ?? true,
  });
  return { dispatcher, sent, send };
}

function rejected(result: DispatchResult) {
  if (result.status !== "rejected") {
    throw new Error(`expected a rejection, received ${result.status}`);
  }
  return result;
}

describe("telemetry dispatcher", () => {
  it("fills the common envelope from the caller context and injected clock", async () => {
    const { dispatcher, sent } = harness();

    const result = dispatcher.dispatch("account_created", { locale: "en-US" }, context);
    expect(result).toEqual({ status: "queued", eventId: "evt_1" });

    await dispatcher.flush();

    expect(sent).toEqual([
      {
        event_id: "evt_1",
        name: "account_created",
        occurred_at: "2026-01-02T03:04:05.678Z",
        user_id: "user_opaque_1",
        anonymous_id: "anon_1",
        session_id: "session_1",
        platform: "web",
        app_version: "0.1.0",
        locale: "en-US",
        payload: { locale: "en-US" },
      },
    ]);
    expect(sent[0]).not.toHaveProperty("correlation_id");
  });

  it("rejects an event name the taxonomy does not declare", async () => {
    const { dispatcher, send } = harness();

    const result = rejected(
      dispatcher.dispatch(
        "made_up_event" as EventName,
        {} as EventPayloads[EventName],
        context,
      ),
    );

    expect(result.reason).toBe("unknown_event");
    expect(result.event).toBe("made_up_event");
    expect(send).not.toHaveBeenCalled();
  });

  it("rejects a payload that fails schema validation and names the failing path", async () => {
    const { dispatcher, send } = harness();

    const missing = rejected(
      dispatcher.dispatch(
        "account_created",
        {} as EventPayloads["account_created"],
        context,
      ),
    );
    expect(missing.reason).toBe("invalid_payload");
    expect(missing.event).toBe("account_created");
    expect(missing.path).toBe("/payload/locale");

    const wrongType = rejected(
      dispatcher.dispatch(
        "digest_viewed",
        { digestHour: 24 } as EventPayloads["digest_viewed"],
        context,
      ),
    );
    expect(wrongType.reason).toBe("invalid_payload");
    expect(wrongType.path).toBe("/payload/digestHour");

    expect(send).not.toHaveBeenCalled();
  });

  it("suppresses every event until consent is accepted and suppresses again on withdrawal", async () => {
    const { dispatcher, send } = harness({ consent: false });

    expect(dispatcher.dispatch("invite_sent", { status: "sent" }, context)).toEqual({
      status: "suppressed",
      reason: "consent",
    });
    expect(dispatcher.dispatch("thread_opened", { kind: "owner_shadow" }, context)).toEqual({
      status: "suppressed",
      reason: "consent",
    });
    await dispatcher.flush();
    expect(send).not.toHaveBeenCalled();

    dispatcher.setConsent(true);
    dispatcher.dispatch("invite_sent", { status: "sent" }, context);
    await dispatcher.flush();
    expect(send).toHaveBeenCalledTimes(1);

    dispatcher.setConsent(false);
    expect(dispatcher.dispatch("invite_sent", { status: "sent" }, context)).toEqual({
      status: "suppressed",
      reason: "consent",
    });
    await dispatcher.flush();
    expect(send).toHaveBeenCalledTimes(1);
  });

  it("clears queued events when consent is withdrawn before delivery", async () => {
    const { dispatcher, send } = harness();

    dispatcher.dispatch("invite_sent", { status: "sent" }, context);
    dispatcher.setConsent(false);
    await dispatcher.flush();

    expect(send).not.toHaveBeenCalled();
  });

  it("rejects email addresses in an event payload without echoing the value", () => {
    const { dispatcher, send } = harness();
    const email = "ada@example.com";

    const result = rejected(
      dispatcher.dispatch(
        "invite_sent",
        { status: email } as EventPayloads["invite_sent"],
        context,
      ),
    );

    expect(result.reason).toBe("personal_data");
    expect(result.path).toBe("/payload/status");
    expect(JSON.stringify(result)).not.toContain(email);
    expect(send).not.toHaveBeenCalled();
  });

  it("rejects display-name and free-text fields", () => {
    const { dispatcher, send } = harness();

    const displayName = rejected(
      dispatcher.dispatch(
        "invite_sent",
        { status: "sent", displayName: "Ada Lovelace" } as unknown as EventPayloads["invite_sent"],
        context,
      ),
    );
    expect(displayName.reason).toBe("personal_data");
    expect(displayName.path).toBe("/payload/displayName");

    const freeTextValue = rejected(
      dispatcher.dispatch(
        "invite_sent",
        { status: "Ada Lovelace" } as EventPayloads["invite_sent"],
        context,
      ),
    );
    expect(freeTextValue.reason).toBe("personal_data");

    const freeTextField = rejected(
      dispatcher.dispatch(
        "invite_sent",
        { status: "sent", body: "see you at seven" } as unknown as EventPayloads["invite_sent"],
        context,
      ),
    );
    expect(freeTextField.reason).toBe("personal_data");
    expect(freeTextField.path).toBe("/payload/body");

    const longText = rejected(
      dispatcher.dispatch(
        "invite_sent",
        { status: "a".repeat(65) } as EventPayloads["invite_sent"],
        context,
      ),
    );
    expect(longText.reason).toBe("personal_data");

    expect(send).not.toHaveBeenCalled();
  });

  it("propagates the caller's correlation identifier and rejects a required one that is absent", async () => {
    const { dispatcher, sent } = harness();
    const correlated: TelemetryContext = { ...context, correlation_id: "corr_42" };

    dispatcher.dispatch(
      "memory_corrected",
      { kind: "preference" },
      correlated,
    );
    await dispatcher.flush();
    expect(sent[0]?.correlation_id).toBe("corr_42");

    const result = rejected(
      dispatcher.dispatch("model_call_completed", {
        status: "failed",
        modelVersion: "model-1",
      }, context),
    );
    expect(result.reason).toBe("missing_correlation_id");
    expect(result.path).toBe("/correlation_id");
    expect(sent).toHaveLength(1);
  });

  it("keeps memory and message text out of the correction event", () => {
    const { dispatcher, send } = harness();
    const content = "I prefer morning meetings.";

    const result = rejected(
      dispatcher.dispatch(
        "memory_corrected",
        { kind: "preference", content } as unknown as EventPayloads["memory_corrected"],
        { ...context, correlation_id: "corr_42" },
      ),
    );

    expect(result.reason).toBe("personal_data");
    expect(result.path).toBe("/payload/content");
    expect(JSON.stringify(result)).not.toContain(content);
    expect(send).not.toHaveBeenCalled();
  });

  it("drops a failed delivery without throwing and keeps delivering later events", async () => {
    let attempts = 0;
    const send = vi.fn(async () => {
      attempts += 1;
      if (attempts === 1) {
        throw new Error("offline");
      }
    });
    const { dispatcher } = harness({ send });

    expect(() =>
      dispatcher.dispatch("invite_sent", { status: "sent" }, context),
    ).not.toThrow();
    await dispatcher.flush();

    dispatcher.dispatch("invite_sent", { status: "sent" }, context);
    await dispatcher.flush();

    expect(send).toHaveBeenCalledTimes(2);
  });

  it("returns before an in-flight transport settles", async () => {
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    const { dispatcher } = harness({ send: () => gate });

    const result = dispatcher.dispatch("invite_sent", { status: "sent" }, context);
    expect(result.status).toBe("queued");

    release();
    await dispatcher.flush();
  });

  it("refuses a non-positive queue size at construction", () => {
    expect(() =>
      createTelemetryDispatcher({
        transport: { send: () => undefined },
        clock: () => new Date(),
        idFactory: () => "evt_1",
        maxQueueSize: 0,
      }),
    ).toThrow(RangeError);
  });
});
