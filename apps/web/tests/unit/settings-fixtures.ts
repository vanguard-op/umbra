import type { components } from "../../lib/api/schema";

export type PolicyRule = components["schemas"]["PolicyRule"];
export type Shadow = components["schemas"]["Shadow"];
export type ShadowMemory = components["schemas"]["ShadowMemory"];
export type UserView = components["schemas"]["UserView"];

const CREATED_AT = "2026-12-01T09:00:00.000Z";

export interface RuleFixtureOptions {
  scopeType?: PolicyRule["scopeType"];
  scopeId?: string;
  actionCategory?: PolicyRule["actionCategory"];
  decision?: PolicyRule["decision"];
  spendLimitCents?: number;
  quietStart?: string;
  quietEnd?: string;
}

/** A complete PolicyRule; an omitted optional field stays absent, as the contract projects it. */
export function policyRule(id: string, options: RuleFixtureOptions = {}): PolicyRule {
  return {
    id,
    userId: "user-owner",
    scopeType: options.scopeType ?? "global",
    ...(options.scopeId === undefined ? {} : { scopeId: options.scopeId }),
    actionCategory: options.actionCategory ?? "purchases",
    decision: options.decision ?? "ask",
    ...(options.spendLimitCents === undefined
      ? {}
      : { spendLimitCents: options.spendLimitCents }),
    ...(options.quietStart === undefined ? {} : { quietStart: options.quietStart }),
    ...(options.quietEnd === undefined ? {} : { quietEnd: options.quietEnd }),
    approvalWindowMinutes: 1440,
    createdAt: CREATED_AT,
    updatedAt: CREATED_AT,
  };
}

export interface MemoryFixtureOptions {
  kind?: ShadowMemory["kind"];
  status?: ShadowMemory["status"];
  sourceThreadId?: string | null;
  sourceMessageId?: string | null;
}

export function shadowMemory(
  id: string,
  content: string,
  options: MemoryFixtureOptions = {},
): ShadowMemory {
  return {
    id,
    shadowId: "shadow-1",
    kind: options.kind ?? "preference",
    content,
    confidence: 0.9,
    status: options.status ?? "active",
    ...(options.sourceThreadId === undefined
      ? {}
      : { sourceThreadId: options.sourceThreadId }),
    ...(options.sourceMessageId === undefined
      ? {}
      : { sourceMessageId: options.sourceMessageId }),
    createdAt: CREATED_AT,
    updatedAt: CREATED_AT,
  };
}

export function userView(overrides: Partial<UserView> = {}): UserView {
  return {
    id: "user-owner",
    displayName: "Dana Whitfield",
    email: "dana@example.com",
    locale: "en-US",
    timeZone: "Europe/Berlin",
    role: "user",
    status: "active",
    createdAt: CREATED_AT,
    ...overrides,
  };
}

/** A complete Shadow, including the four voice fields schema.md declares (FEAT-013). */
export function shadowView(overrides: Partial<Shadow> = {}): Shadow {
  return {
    id: "shadow-1",
    userId: "user-owner",
    name: "Umbra",
    tone: "plain",
    formality: "neutral",
    replyLength: "balanced",
    emojiUse: "sparing",
    status: "active",
    modelVersion: "test-model",
    createdAt: CREATED_AT,
    ...overrides,
  };
}
