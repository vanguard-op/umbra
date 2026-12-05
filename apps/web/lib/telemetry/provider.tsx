"use client";

/**
 * Telemetry provider for the owner web client (analytics.md).
 *
 * The provider owns consent state and the common envelope; the shared dispatcher in `@umbra/core`
 * validates every event and sends nothing until the privacy notice is accepted. Product events are
 * emitted by client leaves after a trigger; the age gate and the invite page never emit.
 */
import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";

import {
  createTelemetryDispatcher,
  type DispatchResult,
  type EventName,
  type EventPayloads,
  type TelemetryContext,
  type TelemetryDispatcher,
} from "@umbra/core";

import {
  createWebTelemetryTransport,
  resolveAnalyticsEndpoint,
  type WebTelemetryTransport,
} from "./transport";

export interface TelemetryIdentity {
  /** Pseudonymous account identifier from the session projection; never an email or display name. */
  user_id?: string;
  session_id?: string;
  locale?: string;
  app_version?: string;
}

export interface TelemetryClient {
  dispatch<K extends EventName>(
    name: K,
    payload: EventPayloads[K],
    options?: { correlationId?: string },
  ): DispatchResult;
  setConsent(accepted: boolean): void;
  identify(identity: TelemetryIdentity): void;
  reportError(error: unknown, details: { route: string; correlationId?: string }): void;
}

export interface TelemetryProviderProps {
  children: ReactNode;
  /** Initial privacy-notice decision; a settings task flips it through `setConsent`. */
  consent?: boolean;
  identity?: TelemetryIdentity;
  transport?: WebTelemetryTransport;
  release?: string;
}

const TelemetryContext = createContext<TelemetryClient | null>(null);

const ANONYMOUS_ID_KEY = "umbra.anonymous_id";

function newIdentifier(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `anon-${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

function readAnonymousId(): string {
  if (typeof window === "undefined") return newIdentifier();
  try {
    const stored = window.localStorage.getItem(ANONYMOUS_ID_KEY);
    if (stored !== null && stored.length > 0) return stored;
  } catch {
    // Storage can be disabled; the tab keeps an in-memory identifier instead.
  }
  const created = newIdentifier();
  try {
    window.localStorage.setItem(ANONYMOUS_ID_KEY, created);
  } catch {
    // Non-fatal: the identifier lasts for this page.
  }
  return created;
}

function currentLocale(): string {
  if (typeof document === "undefined") return "en-US";
  const language = document.documentElement.lang;
  return language.length > 0 ? language : "en-US";
}

function defaultRelease(): string {
  const configured = process.env.NEXT_PUBLIC_UMBRA_RELEASE?.trim();
  return configured === undefined || configured.length === 0 ? "0.0.0-dev" : configured;
}

export function TelemetryProvider({
  children,
  consent = false,
  identity,
  transport,
  release,
}: TelemetryProviderProps): ReactNode {
  const [anonymousId] = useState(readAnonymousId);
  const [sessionId] = useState(newIdentifier);
  const identityRef = useRef<TelemetryIdentity>({
    ...identity,
    user_id: identity?.user_id ?? anonymousId,
  });
  const dispatcherRef = useRef<TelemetryDispatcher | null>(null);
  const transportRef = useRef<WebTelemetryTransport | null>(null);
  if (transportRef.current === null) {
    transportRef.current = transport ?? createWebTelemetryTransport(resolveAnalyticsEndpoint());
  }

  const getDispatcher = (): TelemetryDispatcher => {
    if (dispatcherRef.current === null) {
      const activeTransport = transportRef.current;
      if (activeTransport === null) {
        throw new Error("Telemetry transport could not be initialised.");
      }
      dispatcherRef.current = createTelemetryDispatcher({
        transport: activeTransport,
        clock: () => new Date(),
        idFactory: newIdentifier,
        consent,
      });
    }
    return dispatcherRef.current;
  };

  const clientRef = useRef<TelemetryClient | null>(null);
  if (clientRef.current === null) {
    clientRef.current = {
      dispatch(name, payload, options) {
        const current = identityRef.current;
        const context: TelemetryContext = {
          user_id: current.user_id ?? anonymousId,
          anonymous_id: anonymousId,
          session_id: current.session_id ?? sessionId,
          platform: "web",
          app_version: current.app_version ?? release ?? defaultRelease(),
          locale: current.locale ?? currentLocale(),
          ...(options?.correlationId === undefined
            ? {}
            : { correlation_id: options.correlationId }),
        };
        return getDispatcher().dispatch(name, payload, context);
      },
      setConsent(accepted) {
        getDispatcher().setConsent(accepted);
      },
      identify(next) {
        identityRef.current = { ...identityRef.current, ...next };
      },
      reportError(error, details) {
        if (transportRef.current === null) return;
        // Drop the stack's first line: it repeats the error message and could carry content from a
        // provider or user string. The frames identify the release and route without that text.
        const stack =
          error instanceof Error && typeof error.stack === "string"
            ? error.stack.split("\n").slice(1).join("\n")
            : undefined;
        const report = {
          kind: "client_error" as const,
          release: identityRef.current.app_version ?? release ?? defaultRelease(),
          route: details.route,
          occurred_at: new Date().toISOString(),
          ...(stack === undefined || stack.length === 0 ? {} : { stack }),
          ...(details.correlationId === undefined
            ? {}
            : { correlation_id: details.correlationId }),
        };
        void transportRef.current.sendError(report);
      },
    };
  }

  useEffect(() => {
    getDispatcher().setConsent(consent);
    // The dispatcher is stable for the provider's lifetime; only the consent input changes here.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [consent]);

  return <TelemetryContext.Provider value={clientRef.current}>{children}</TelemetryContext.Provider>;
}

export function useTelemetry(): TelemetryClient {
  const client = useContext(TelemetryContext);
  if (client === null) {
    throw new Error("useTelemetry must be used inside TelemetryProvider.");
  }
  return client;
}
