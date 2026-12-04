import { Ajv2020 } from "ajv/dist/2020.js";
import type { ErrorObject, ValidateFunction } from "ajv";
import telemetrySchema from "./schema.json" with { type: "json" };
import {
  EVENTS_REQUIRING_CORRELATION,
  EVENT_IDS,
  type EventName,
  type EventPayloads,
  type TelemetryContext,
  type TelemetryEvent,
} from "./events.js";

/**
 * Analytics delivery boundary (NFR-037): core forwards accepted events to an injected transport.
 * Sampling, aggregation, retention, and deletion belong to the analytics pipeline, not this package.
 */
export interface TelemetryTransport {
  send(event: TelemetryEvent): Promise<void> | void;
}

export interface TelemetryDispatcherOptions {
  transport: TelemetryTransport;
  /** Injected so tests and the app control the envelope timestamp without a wall clock. */
  clock: () => Date;
  /** Injected opaque identifier source for the event envelope. */
  idFactory: () => string;
  /** Initial consent state. Suppressed until the app reports the privacy notice accepted. */
  consent?: boolean;
  /** In-memory ceiling; the oldest event is dropped when the queue is full. */
  maxQueueSize?: number;
}

export type DispatchRejectionReason =
  | "unknown_event"
  | "invalid_payload"
  | "personal_data"
  | "missing_correlation_id"
  | "internal_error";

export type DispatchResult =
  | { status: "queued"; eventId: string }
  | { status: "suppressed"; reason: "consent" }
  | { status: "rejected"; reason: DispatchRejectionReason; event: string; path: string };

export interface TelemetryDispatcher {
  dispatch<K extends EventName>(
    name: K,
    payload: EventPayloads[K],
    context: TelemetryContext,
  ): DispatchResult;
  flush(): Promise<void>;
  setConsent(accepted: boolean): void;
}

const DEFAULT_MAX_QUEUE_SIZE = 200;
const MAX_VALUE_LENGTH = 64;
const EMAIL_PATTERN =
  /[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+/;

/**
 * Field names that would carry personal data or free text. The schema already rejects unknown
 * fields; this scan gives a distinct failure before validation and catches a field that slipped
 * into an event definition during review.
 */
const FORBIDDEN_KEY_TOKENS = new Set([
  "address",
  "body",
  "comment",
  "comments",
  "content",
  "contents",
  "description",
  "detail",
  "details",
  "email",
  "emailaddress",
  "firstname",
  "freeform",
  "freetext",
  "fullname",
  "mail",
  "memory",
  "message",
  "messages",
  "name",
  "names",
  "note",
  "notes",
  "phone",
  "subject",
  "text",
  "transcript",
  "username",
]);

function isEventName(value: string): value is EventName {
  return Object.hasOwn(EVENT_IDS, value);
}

function keyTokens(key: string): string[] {
  return key
    .replace(/([a-z0-9])([A-Z])/g, "$1_$2")
    .replace(/[^A-Za-z0-9]+/g, "_")
    .toLowerCase()
    .split("_")
    .filter((token) => token.length > 0);
}

/**
 * Rejects any payload that could carry identity or conversation content: an email address, a
 * display-name-shaped value, a free-text length, or a field named for text or identity. The failure
 * names the path only, never the value.
 */
export function scanForPersonalData(value: unknown, path = "/payload"): string | null {
  if (typeof value === "string") {
    if (EMAIL_PATTERN.test(value) || /\s/.test(value) || value.length > MAX_VALUE_LENGTH) {
      return path;
    }
    return null;
  }

  if (Array.isArray(value)) {
    for (let index = 0; index < value.length; index += 1) {
      const found = scanForPersonalData(value[index], `${path}/${index}`);
      if (found !== null) return found;
    }
    return null;
  }

  if (value !== null && typeof value === "object") {
    for (const [key, child] of Object.entries(value)) {
      if (keyTokens(key).some((token) => FORBIDDEN_KEY_TOKENS.has(token))) {
        return `${path}/${key}`;
      }
      const found = scanForPersonalData(child, `${path}/${key}`);
      if (found !== null) return found;
    }
  }

  return null;
}

function validationPath(error: ErrorObject | undefined): string {
  if (error === undefined) return "/";
  const missing =
    error.keyword === "required"
      ? (error.params as { missingProperty?: string }).missingProperty
      : undefined;
  if (missing !== undefined) {
    return `${error.instancePath}/${missing}`;
  }
  return error.instancePath.length > 0 ? error.instancePath : "/";
}

/**
 * Consent-gated dispatcher. It validates, scans, and enqueues synchronously, then hands events to
 * the transport without blocking the caller. A transport failure drops that event and leaves the
 * queue usable; nothing is written to storage and no timer is started.
 */
export function createTelemetryDispatcher(
  options: TelemetryDispatcherOptions,
): TelemetryDispatcher {
  const { transport, clock, idFactory } = options;
  const maxQueueSize = options.maxQueueSize ?? DEFAULT_MAX_QUEUE_SIZE;
  if (!Number.isInteger(maxQueueSize) || maxQueueSize < 1) {
    throw new RangeError("maxQueueSize must be a positive integer");
  }

  const ajv = new Ajv2020({ allErrors: false, strict: true });
  const validate: ValidateFunction<TelemetryEvent> = ajv.compile<TelemetryEvent>(
    telemetrySchema,
  );

  let consent = options.consent ?? false;
  const queue: TelemetryEvent[] = [];
  let scheduled = false;
  let flushing: Promise<void> | null = null;

  function flush(): Promise<void> {
    if (flushing !== null) return flushing;
    flushing = (async () => {
      try {
        // Yield once so `flushing` is assigned before an empty queue can clear it.
        await Promise.resolve();
        while (consent && queue.length > 0) {
          const event = queue.shift();
          if (event === undefined) return;
          try {
            await transport.send(event);
          } catch {
            // Offline or a failing endpoint: drop this event rather than retrying forever.
          }
        }
      } finally {
        flushing = null;
      }
    })();
    return flushing;
  }

  function scheduleFlush(): void {
    if (scheduled || !consent || queue.length === 0) return;
    scheduled = true;
    queueMicrotask(() => {
      scheduled = false;
      if (consent && queue.length > 0) {
        void flush();
      }
    });
  }

  function enqueue(event: TelemetryEvent): void {
    queue.push(event);
    if (queue.length > maxQueueSize) queue.shift();
    scheduleFlush();
  }

  function dispatch<K extends EventName>(
    name: K,
    payload: EventPayloads[K],
    context: TelemetryContext,
  ): DispatchResult {
    try {
      const eventName = String(name);
      if (!isEventName(eventName)) {
        return {
          status: "rejected",
          reason: "unknown_event",
          event: eventName,
          path: "/name",
        };
      }

      // Consent is an input. Bill no event, including this one, until the notice is accepted.
      if (!consent) {
        return { status: "suppressed", reason: "consent" };
      }

      if (
        EVENTS_REQUIRING_CORRELATION.has(eventName) &&
        (context.correlation_id === undefined || context.correlation_id.length === 0)
      ) {
        return {
          status: "rejected",
          reason: "missing_correlation_id",
          event: eventName,
          path: "/correlation_id",
        };
      }

      const personalDataPath = scanForPersonalData(payload);
      if (personalDataPath !== null) {
        return {
          status: "rejected",
          reason: "personal_data",
          event: eventName,
          path: personalDataPath,
        };
      }

      const event: TelemetryEvent = {
        event_id: idFactory(),
        name: eventName,
        occurred_at: clock().toISOString(),
        user_id: context.user_id,
        anonymous_id: context.anonymous_id,
        session_id: context.session_id,
        platform: context.platform,
        app_version: context.app_version,
        locale: context.locale,
        ...(context.correlation_id === undefined
          ? {}
          : { correlation_id: context.correlation_id }),
        payload,
      };

      if (!validate(event)) {
        return {
          status: "rejected",
          reason: "invalid_payload",
          event: eventName,
          path: validationPath(validate.errors?.[0]),
        };
      }

      enqueue(event);
      return { status: "queued", eventId: event.event_id };
    } catch {
      return {
        status: "rejected",
        reason: "internal_error",
        event: String(name),
        path: "/",
      };
    }
  }

  function setConsent(accepted: boolean): void {
    if (!accepted) {
      consent = false;
      queue.length = 0;
      return;
    }
    consent = true;
    scheduleFlush();
  }

  return { dispatch, flush, setConsent };
}
