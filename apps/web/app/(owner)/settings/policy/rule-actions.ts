"use server";

import { revalidatePath } from "next/cache";

import type { components } from "../../../../lib/api/schema";

import {
  isValidClock,
  type PolicyActionCategory,
  type PolicyDecision,
  type PolicyScopeType,
} from "../format";
import { actionFailure, ownerClient } from "../session";
import type { ActionResult } from "../types";

export interface RuleInput {
  /** Null creates a new rule; the editor's Save owns the distinction. */
  ruleId: string | null;
  scopeType: PolicyScopeType;
  scopeId: string | null;
  actionCategory: PolicyActionCategory;
  decision: PolicyDecision;
  spendLimitCents: number | null;
  quietStart: string | null;
  quietEnd: string | null;
  /** True when an existing window was emptied; a new rule never clears one. */
  clearQuietWindow: boolean;
  /** True when an existing spend limit was emptied; a new rule never clears one. */
  clearSpendLimit: boolean;
}

const SCOPES: readonly PolicyScopeType[] = [
  "global",
  "category",
  "relationship",
  "group",
];
const CATEGORIES: readonly PolicyActionCategory[] = [
  "messaging",
  "scheduling",
  "purchases",
  "data_sharing",
];
const DECISIONS: readonly PolicyDecision[] = ["allow", "ask", "block"];

function validScope(input: RuleInput): boolean {
  if (!SCOPES.includes(input.scopeType)) return false;
  if (input.scopeType === "relationship" || input.scopeType === "group") {
    return input.scopeId !== null && input.scopeId.length > 0;
  }
  return true;
}

function validSpend(value: number | null): boolean {
  return value === null || (Number.isInteger(value) && value >= 0);
}

function validQuiet(start: string | null, end: string | null): boolean {
  if (start === null && end === null) return true;
  if (start === null || end === null) return false;
  return isValidClock(start) && isValidClock(end);
}

/**
 * Creates or updates one rule (C-001 `createPolicyRule` / `updatePolicyRule`, Screen 13).
 *
 * Quiet hours are validated as the pair Screen 13 declares: both empty, both well formed, or a
 * rejected submission. An equal start and end stays legal and carries no window (FEAT-005). An
 * update that clears both fields writes the equal pair the specification defines as "no window";
 * the contract has no null for that property, so this is its documented encoding.
 */
export async function saveRuleAction(input: RuleInput): Promise<ActionResult> {
  if (!validScope(input)) return { ok: false, code: "invalid" };
  if (!CATEGORIES.includes(input.actionCategory)) return { ok: false, code: "invalid" };
  if (!DECISIONS.includes(input.decision)) return { ok: false, code: "invalid" };
  if (!validSpend(input.spendLimitCents)) return { ok: false, code: "invalid" };
  if (!validQuiet(input.quietStart, input.quietEnd)) return { ok: false, code: "invalid" };

  const scoped = input.scopeType === "relationship" || input.scopeType === "group";

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  if (input.ruleId === null) {
    const body: components["schemas"]["CreatePolicyRuleRequest"] = {
      scopeType: input.scopeType,
      actionCategory: input.actionCategory,
      decision: input.decision,
      ...(scoped && input.scopeId !== null ? { scopeId: input.scopeId } : {}),
      ...(input.spendLimitCents === null
        ? {}
        : { spendLimitCents: input.spendLimitCents }),
      ...(input.quietStart === null || input.quietEnd === null
        ? {}
        : { quietStart: input.quietStart, quietEnd: input.quietEnd }),
    };
    const created = await owner.client.call("createPolicyRule", { body });
    if (!created.ok) return actionFailure(created.failure);
    revalidatePath("/settings/policy");
    return { ok: true };
  }

  const clearingWindow = input.quietStart === null && input.quietEnd === null;
  const quiet: Pick<
    components["schemas"]["UpdatePolicyRuleRequest"],
    "quietStart" | "quietEnd"
  > = clearingWindow
    ? // Clearing a saved window needs the equal pair FEAT-005 defines as "no window". An
      // unchanged empty pair is omitted so the rule keeps its stored state.
      input.clearQuietWindow
      ? { quietStart: "00:00", quietEnd: "00:00" }
      : {}
    : input.quietStart !== null && input.quietEnd !== null
      ? { quietStart: input.quietStart, quietEnd: input.quietEnd }
      : {};

  const update: components["schemas"]["UpdatePolicyRuleRequest"] = {
    scopeType: input.scopeType,
    actionCategory: input.actionCategory,
    decision: input.decision,
    ...(scoped && input.scopeId !== null ? { scopeId: input.scopeId } : {}),
    // C-001 revision 9: a blank field clears a saved ceiling, and an untouched saved limit stays
    // until the owner changes it. An already-empty ceiling omits the property, which also leaves it
    // unchanged.
    ...(input.spendLimitCents === null
      ? input.clearSpendLimit
        ? { spendLimitCents: null }
        : {}
      : { spendLimitCents: input.spendLimitCents }),
    ...quiet,
  };
  const result = await owner.client.call("updatePolicyRule", {
    path: { ruleId: input.ruleId },
    body: update,
  });
  if (!result.ok) return actionFailure(result.failure);
  revalidatePath("/settings/policy");
  revalidatePath(`/settings/policy/${input.ruleId}`);
  return { ok: true };
}

/** Deletes one rule and restores the broader default for its scope (C-001, Screen 13). */
export async function deleteRuleAction(ruleId: string): Promise<ActionResult> {
  if (ruleId.length === 0) return { ok: false, code: "invalid" };

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const result = await owner.client.call("deletePolicyRule", { path: { ruleId } });
  if (!result.ok) return actionFailure(result.failure);
  revalidatePath("/settings/policy");
  return { ok: true };
}
