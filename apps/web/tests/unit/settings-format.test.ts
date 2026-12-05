import { describe, expect, it } from "vitest";

import {
  defaultDecisionFor,
  formatRuleWindow,
  formatSpend,
  isValidTimeZone,
  memorySource,
  moreSpecificRule,
  optional,
  quietWindow,
  scopeLabel,
} from "../../app/(owner)/settings/format";
import { policyRule, shadowMemory } from "./settings-fixtures";

describe("quietWindow", () => {
  it("classifies the four declared quiet states", () => {
    expect(quietWindow("", "").state).toBe("not-set");
    expect(quietWindow("22:00", "22:00").state).toBe("equal");
    expect(quietWindow("22:00", "07:00")).toEqual({
      state: "overnight",
      window: "22:00–07:00",
    });
    expect(quietWindow("09:00", "17:00").state).toBe("daytime");
  });

  it("treats a single field or a malformed time as invalid", () => {
    expect(quietWindow("22:00", "").state).toBe("invalid");
    expect(quietWindow("", "07:00").state).toBe("invalid");
    expect(quietWindow("25:00", "07:00").state).toBe("invalid");
    expect(quietWindow("7:00", "07:00").state).toBe("invalid");
  });
});

describe("defaultDecisionFor", () => {
  it("reads the account-wide rule and falls back to the FEAT-005 default", () => {
    const rules = [
      policyRule("global-messaging", {
        scopeType: "global",
        actionCategory: "messaging",
        decision: "block",
      }),
    ];

    expect(defaultDecisionFor(rules, "messaging")).toBe("block");
    expect(defaultDecisionFor(rules, "purchases")).toBe("ask");
    expect(defaultDecisionFor(rules, "data_sharing")).toBe("block");
  });
});

describe("moreSpecificRule", () => {
  it("finds a narrower rule for the same action category only", () => {
    const broader = policyRule("global", { scopeType: "global", actionCategory: "scheduling" });
    const narrower = policyRule("friend", {
      scopeType: "relationship",
      scopeId: "friendship-1",
      actionCategory: "scheduling",
    });
    const otherCategory = policyRule("friend-shopping", {
      scopeType: "relationship",
      scopeId: "friendship-1",
      actionCategory: "purchases",
    });

    expect(moreSpecificRule([broader, narrower, otherCategory], broader)).toBe(narrower);
    expect(moreSpecificRule([narrower], narrower)).toBeUndefined();
  });
});

describe("scopeLabel", () => {
  const names = {
    friendships: { "friendship-1": "Ravi Menon" },
    groups: { "group-1": "Climbing" },
  };

  it("names a known scope and degrades a removed one", () => {
    expect(
      scopeLabel(
        policyRule("a", { scopeType: "relationship", scopeId: "friendship-1" }),
        names,
      ),
    ).toBe("Ravi Menon");
    expect(
      scopeLabel(policyRule("b", { scopeType: "group", scopeId: "group-1" }), names),
    ).toBe("Group Climbing");
    expect(
      scopeLabel(policyRule("c", { scopeType: "group", scopeId: "gone" }), names),
    ).toBe("Removed friend or group");
    expect(scopeLabel(policyRule("d", { scopeType: "global" }), names)).toBe("Everyone");
  });
});

describe("formatSpend", () => {
  it("renders cents as the purchase amount the owner typed", () => {
    expect(formatSpend(5_000, "en-US")).toBe("$50.00");
    expect(formatSpend(0, "en-US")).toBe("$0.00");
  });
});

describe("optional", () => {
  it("treats the projection's explicit null as an absent field", () => {
    expect(optional(null)).toBeUndefined();
    expect(optional(undefined)).toBeUndefined();
    expect(optional(0)).toBe(0);
    expect(optional("")).toBe("");
  });
});

describe("formatRuleWindow", () => {
  it("does not call a string method on the projection's null quiet hours", () => {
    const rule = {
      ...policyRule("rule-1", { actionCategory: "scheduling" }),
      spendLimitCents: null,
      quietStart: null,
      quietEnd: null,
      scopeId: null,
    } as unknown as ReturnType<typeof policyRule>;

    expect(formatRuleWindow(rule)).toBeUndefined();
    expect(scopeLabel(rule, { friendships: {}, groups: {} })).toBe("Everyone");
  });
});

describe("memorySource", () => {
  it("keeps the links the memory still has and drops a cleared one", () => {
    expect(
      memorySource(
        shadowMemory("memory-1", "Prefers morning calls", {
          sourceThreadId: "thread-1",
          sourceMessageId: "message-1",
        }),
      ),
    ).toEqual({ threadId: "thread-1", messageId: "message-1" });

    expect(
      memorySource(
        shadowMemory("memory-2", "Has a standing Friday plan", {
          sourceThreadId: null,
          sourceMessageId: null,
        }),
      ),
    ).toEqual({});
  });
});

describe("isValidTimeZone", () => {
  it("accepts IANA zones and rejects a malformed or unknown one", () => {
    expect(isValidTimeZone("Europe/Berlin")).toBe(true);
    expect(isValidTimeZone("Etc/UTC")).toBe(true);
    expect(isValidTimeZone("Mars/Olympus")).toBe(false);
    expect(isValidTimeZone("../etc/passwd")).toBe(false);
  });
});
