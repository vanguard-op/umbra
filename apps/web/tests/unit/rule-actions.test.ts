import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  call: vi.fn(),
  ownerClient: vi.fn(),
  revalidatePath: vi.fn(),
}));

vi.mock("next/cache", () => ({ revalidatePath: mocks.revalidatePath }));
vi.mock("../../app/(owner)/settings/session", () => ({
  ownerClient: mocks.ownerClient,
  actionFailure: (failure: { code: string; correlationId?: string }) => ({
    ok: false,
    code: failure.code,
    ...(failure.correlationId === undefined
      ? {}
      : { correlationId: failure.correlationId }),
  }),
}));

import {
  saveRuleAction,
  type RuleInput,
} from "../../app/(owner)/settings/policy/rule-actions";

const BASE: Omit<
  RuleInput,
  "ruleId" | "spendLimitCents" | "clearSpendLimit"
> = {
  scopeType: "global",
  scopeId: null,
  actionCategory: "purchases",
  decision: "allow",
  quietStart: null,
  quietEnd: null,
  clearQuietWindow: false,
};

beforeEach(() => {
  mocks.call.mockReset().mockResolvedValue({ ok: true });
  mocks.ownerClient.mockReset().mockResolvedValue({
    ok: true,
    client: { call: mocks.call },
  });
  mocks.revalidatePath.mockReset();
});

describe("saveRuleAction spend limit (C-001 revision 9)", () => {
  it("sends null when an existing spend limit is cleared", async () => {
    const result = await saveRuleAction({
      ...BASE,
      ruleId: "rule-1",
      spendLimitCents: null,
      clearSpendLimit: true,
    });

    expect(result).toEqual({ ok: true });
    expect(mocks.call).toHaveBeenCalledWith("updatePolicyRule", {
      path: { ruleId: "rule-1" },
      body: expect.objectContaining({ spendLimitCents: null }),
    });
  });

  it("omits the property when the saved rule has no spend limit", async () => {
    await saveRuleAction({
      ...BASE,
      ruleId: "rule-1",
      spendLimitCents: null,
      clearSpendLimit: false,
    });

    const body = mocks.call.mock.calls[0]?.[1]?.body as Record<string, unknown>;
    expect(body).not.toHaveProperty("spendLimitCents");
  });

  it("sends a replaced spend limit", async () => {
    await saveRuleAction({
      ...BASE,
      ruleId: "rule-1",
      spendLimitCents: 7_500,
      clearSpendLimit: false,
    });

    expect(mocks.call).toHaveBeenCalledWith("updatePolicyRule", {
      path: { ruleId: "rule-1" },
      body: expect.objectContaining({ spendLimitCents: 7_500 }),
    });
  });

  it("creates a rule with no spend limit by omitting the property", async () => {
    await saveRuleAction({
      ...BASE,
      ruleId: null,
      spendLimitCents: null,
      clearSpendLimit: false,
    });

    const body = mocks.call.mock.calls[0]?.[1]?.body as Record<string, unknown>;
    expect(mocks.call).toHaveBeenCalledWith("createPolicyRule", { body });
    expect(body).not.toHaveProperty("spendLimitCents");
  });
});
