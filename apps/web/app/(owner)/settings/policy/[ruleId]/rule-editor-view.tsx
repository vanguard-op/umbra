"use client";

import { useId, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Alert } from "@/components/primitives/alert";
import { Button, ButtonLink } from "@/components/primitives/button";
import { Dialog } from "@/components/primitives/dialog";
import { EmptyState } from "@/components/primitives/empty-state";
import { Field } from "@/components/primitives/field";
import { Input } from "@/components/primitives/input";
import { Select } from "@/components/primitives/select";
import { cx } from "@/lib/cn";

import { GroupNameDialog } from "../../../friends/group-name-dialog";
import type { CreateGroupResult } from "../../../friends/action-types";

import { ScreenHeader } from "../../screen-header";
import { ruleEditorCopy } from "../../copy";
import { groupScopeCopy } from "../group-scope-copy";
import {
  POLICY_CATEGORIES,
  categoryLabel,
  decisionLabel,
  formatSpend,
  isValidClock,
  moreSpecificRule,
  optional,
  quietWindow,
  scopeLabel,
  type PolicyActionCategory,
  type PolicyDecision,
  type PolicyRule,
  type PolicyScopeType,
  type ScopeNames,
} from "../../format";
import { useOnline } from "../../use-online";
import type { RuleInput } from "../rule-actions";
import type { ActionResult } from "../../types";

export interface RuleEditorViewProps {
  readonly rule: PolicyRule | null;
  readonly rules: readonly PolicyRule[];
  readonly scopes: ScopeNames;
  /** Member count per group id; a zero count lets the summary say the rule governs no one. */
  readonly groupMemberCounts: Readonly<Record<string, number>>;
  readonly timeZone: string;
  readonly locale: string;
  readonly missing: boolean;
  readonly loadFailed: boolean;
  readonly retryHref: string;
  readonly onSave: (input: RuleInput) => Promise<ActionResult>;
  readonly onDelete: (ruleId: string) => Promise<ActionResult>;
  readonly onCreateGroup: (input: { name: string }) => Promise<CreateGroupResult>;
}

const DECISIONS: readonly PolicyDecision[] = ["allow", "ask", "block"];
const DECISION_BODY: Readonly<Record<PolicyDecision, string>> = {
  allow: ruleEditorCopy.decision.allowBody,
  ask: ruleEditorCopy.decision.askBody,
  block: ruleEditorCopy.decision.blockBody,
};
const DECISION_LABEL: Readonly<Record<PolicyDecision, string>> = {
  allow: ruleEditorCopy.decision.allow,
  ask: ruleEditorCopy.decision.ask,
  block: ruleEditorCopy.decision.block,
};

interface ScopeOption {
  readonly value: string;
  readonly label: string;
}

function scopeOptions(
  current: { scopeType: PolicyScopeType; scopeId: string },
  scopes: ScopeNames,
): readonly ScopeOption[] {
  const options: ScopeOption[] = [
    { value: "global", label: ruleEditorCopy.scope.options.global },
  ];
  if (current.scopeType === "category") {
    options.push({ value: "category", label: ruleEditorCopy.scope.options.category });
  }
  for (const [id, name] of Object.entries(scopes.friendships)) {
    options.push({ value: `relationship:${id}`, label: ruleEditorCopy.scope.friendOption(name) });
  }
  for (const [id, name] of Object.entries(scopes.groups)) {
    options.push({ value: `group:${id}`, label: ruleEditorCopy.scope.groupOption(name) });
  }

  const currentValue =
    current.scopeType === "relationship"
      ? `relationship:${current.scopeId}`
      : current.scopeType === "group"
        ? `group:${current.scopeId}`
        : current.scopeType;
  const present = options.some((option) => option.value === currentValue);
  if (!present && current.scopeType !== "global" && current.scopeType !== "category") {
    options.push({ value: currentValue, label: ruleEditorCopy.scope.removedOption });
  }
  return options;
}

function parseScope(value: string): { scopeType: PolicyScopeType; scopeId: string } {
  if (value.startsWith("relationship:")) {
    return { scopeType: "relationship", scopeId: value.slice("relationship:".length) };
  }
  if (value.startsWith("group:")) {
    return { scopeType: "group", scopeId: value.slice("group:".length) };
  }
  if (value === "category") return { scopeType: "category", scopeId: "" };
  return { scopeType: "global", scopeId: "" };
}

/**
 * Screen 13: one rule's scope, action, decision, spend limit, and quiet hours.
 *
 * The live summary and the decision control occupy the first view; supporting fields follow. The
 * summary is a polite live region so a keyboard user hears the consequence of a change without
 * moving focus. Quiet hours and spend are validated here for the disabled Save and again by the
 * action before it writes (FEAT-005).
 */
export function RuleEditorView({
  rule,
  rules,
  scopes: baseScopes,
  groupMemberCounts,
  timeZone,
  locale,
  missing,
  loadFailed,
  retryHref,
  onSave,
  onDelete,
  onCreateGroup,
}: RuleEditorViewProps) {
  const router = useRouter();
  const online = useOnline();
  const summaryHeadingId = useId();
  const decisionLegendId = useId();
  const scopeSelectId = useId();
  const spendId = useId();
  const quietStartId = useId();
  const quietEndId = useId();

  const initialScope = {
    scopeType: rule?.scopeType ?? "global",
    scopeId: optional(rule?.scopeId) ?? "",
  };
  const [scopeType, setScopeType] = useState<PolicyScopeType>(initialScope.scopeType);
  const [scopeRef, setScopeRef] = useState(initialScope.scopeId);
  const [category, setCategory] = useState<PolicyActionCategory | "">(
    rule?.actionCategory ?? "",
  );
  const [decision, setDecision] = useState<PolicyDecision>(rule?.decision ?? "allow");
  const [spend, setSpend] = useState(
    optional(rule?.spendLimitCents) === undefined
      ? ""
      : String(rule?.spendLimitCents),
  );
  const [quietStart, setQuietStart] = useState(optional(rule?.quietStart) ?? "");
  const [quietEnd, setQuietEnd] = useState(optional(rule?.quietEnd) ?? "");
  const [pending, setPending] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);
  const [saveConflict, setSaveConflict] = useState(false);
  const [deleteFailed, setDeleteFailed] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [createdGroups, setCreatedGroups] = useState<
    readonly { id: string; name: string }[]
  >([]);
  const [groupSheetOpen, setGroupSheetOpen] = useState(false);

  // A group created from this screen joins the options immediately, so the scope can be saved
  // without leaving the rule editor (Screen 13 → Group name sheet).
  const scopes: ScopeNames = {
    friendships: baseScopes.friendships,
    groups: {
      ...baseScopes.groups,
      ...Object.fromEntries(createdGroups.map((group) => [group.id, group.name])),
    },
  };

  const quiet = quietWindow(quietStart, quietEnd);
  const hasWindow = quiet.state === "overnight" || quiet.state === "daytime";
  const startInvalid = quiet.state === "invalid" && (quietStart === "" || !isValidClock(quietStart));
  const endInvalid = quiet.state === "invalid" && (quietEnd === "" || !isValidClock(quietEnd));
  const spendValid = spend === "" || /^\d+$/u.test(spend);
  const hasScopedRef =
    (scopeType !== "relationship" && scopeType !== "group") || scopeRef.length > 0;
  const canSave =
    online &&
    !pending &&
    !deleting &&
    category !== "" &&
    hasScopedRef &&
    spendValid &&
    quiet.state !== "invalid";

  const currentScopeValue =
    scopeType === "relationship"
      ? `relationship:${scopeRef}`
      : scopeType === "group"
        ? `group:${scopeRef}`
        : scopeType;
  const options = scopeOptions({ scopeType, scopeId: scopeRef }, scopes);

  const categoryLabelValue = category === "" ? undefined : categoryLabel(category);
  const scopeSummary =
    scopeType === "global"
      ? ruleEditorCopy.summary.scopeGlobal
      : scopeType === "category"
        ? categoryLabelValue === undefined
          ? ruleEditorCopy.summary.choose
          : ruleEditorCopy.summary.scopeCategory(categoryLabelValue)
        : scopeType === "relationship"
          ? scopes.friendships[scopeRef] === undefined
            ? ruleEditorCopy.scope.removedOption
            : ruleEditorCopy.summary.scopeFriend(scopes.friendships[scopeRef])
          : scopes.groups[scopeRef] === undefined
            ? ruleEditorCopy.scope.removedOption
            : ruleEditorCopy.summary.scopeGroup(scopes.groups[scopeRef]);

  const conflict =
    category === ""
      ? undefined
      : moreSpecificRule(rules, {
          id: rule?.id ?? "",
          scopeType,
          actionCategory: category,
        });

  const title = rule === null ? ruleEditorCopy.newTitle : ruleEditorCopy.editTitle;

  function markDirty(): void {
    setSaveFailed(false);
    setSaveConflict(false);
  }

  function buildInput(): RuleInput {
    const hadSpend = rule?.spendLimitCents !== undefined && rule.spendLimitCents !== null;
    const hadWindow =
      optional(rule?.quietStart) !== undefined && optional(rule?.quietEnd) !== undefined;
    return {
      ruleId: rule?.id ?? null,
      scopeType,
      scopeId:
        scopeType === "relationship" || scopeType === "group" ? scopeRef : null,
      actionCategory: category === "" ? "messaging" : category,
      decision,
      spendLimitCents: spend === "" ? null : Number.parseInt(spend, 10),
      quietStart: hasWindow ? quietStart : null,
      quietEnd: hasWindow ? quietEnd : null,
      clearQuietWindow: hadWindow && !hasWindow,
      clearSpendLimit: hadSpend && spend === "",
    };
  }

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!canSave) return;

    setPending(true);
    setSaveFailed(false);
    setSaveConflict(false);
    const result = await onSave(buildInput());
    setPending(false);

    if (result.ok) {
      router.push("/settings/policy?saved=1");
      return;
    }
    if (result.code === "conflict") {
      setSaveConflict(true);
      return;
    }
    setSaveFailed(true);
  }

  async function confirmDelete(): Promise<void> {
    if (rule === null || deleting) return;
    setDeleting(true);
    setDeleteFailed(false);
    const result = await onDelete(rule.id);
    setDeleting(false);
    if (result.ok) {
      router.push("/settings/policy?deleted=1");
      return;
    }
    setDeleteFailed(true);
    setDeleteOpen(false);
  }

  if (missing) {
    return (
      <div className="flex flex-col gap-8">
        <ScreenHeader
          backHref="/settings/policy"
          backLabel={ruleEditorCopy.back}
          title={ruleEditorCopy.editTitle}
        />
        <EmptyState
          headingLevel={2}
          title={ruleEditorCopy.errors.missingTitle}
          body={ruleEditorCopy.errors.missingBody}
          action={
            <ButtonLink href="/settings/policy" variant="secondary">
              {ruleEditorCopy.back}
            </ButtonLink>
          }
        />
      </div>
    );
  }

  if (loadFailed) {
    return (
      <div className="flex flex-col gap-8">
        <ScreenHeader
          backHref="/settings/policy"
          backLabel={ruleEditorCopy.back}
          title={ruleEditorCopy.editTitle}
        />
        <Alert
          tone="error"
          title={ruleEditorCopy.errors.loadTitle}
          action={
            <ButtonLink href={retryHref} variant="outline">
              {ruleEditorCopy.errors.retry}
            </ButtonLink>
          }
        >
          {ruleEditorCopy.errors.loadBody}
        </Alert>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-8">
      <ScreenHeader
        backHref="/settings/policy"
        backLabel={ruleEditorCopy.back}
        title={title}
        intro={ruleEditorCopy.intro}
      />

      {online ? null : (
        <Alert tone="warning" title={ruleEditorCopy.offline.title}>
          {ruleEditorCopy.offline.body}
        </Alert>
      )}

      <div className="grid items-start gap-8 desktop:grid-cols-5">
        <div className="flex flex-col gap-6 desktop:order-2 desktop:col-span-2 desktop:sticky desktop:top-6">
          <section
            aria-labelledby={summaryHeadingId}
            className="flex flex-col gap-2 rounded-lg bg-dusk-100 p-5 text-dusk-900"
          >
            <h2 id={summaryHeadingId} className="text-label text-dusk-700">
              {ruleEditorCopy.summaryLabel}
            </h2>
            <p className="font-display text-heading-2" aria-live="polite">
              {categoryLabelValue === undefined
                ? ruleEditorCopy.summary.choose
                : ruleEditorCopy.summary.decision(decisionLabel(decision), categoryLabelValue)}
            </p>
            <p className="text-body">{scopeSummary}</p>
            {scopeType === "group" &&
            (groupMemberCounts[scopeRef] ??
              (createdGroups.some((group) => group.id === scopeRef) ? 0 : -1)) === 0 ? (
              <p className="text-caption text-dusk-700">
                {groupScopeCopy.scopeGroupEmpty}
              </p>
            ) : null}
            <ul className="flex flex-wrap gap-x-3 text-caption">
              {spend !== "" && spendValid ? (
                <li>{ruleEditorCopy.summary.spend(formatSpend(Number.parseInt(spend, 10), locale))}</li>
              ) : null}
              <li>
                {quiet.state === "invalid"
                  ? ruleEditorCopy.summary.quietInvalid
                  : quiet.window === undefined
                    ? ruleEditorCopy.summary.noWindow
                    : ruleEditorCopy.summary.quiet(quiet.window)}
              </li>
            </ul>
          </section>
        </div>

        <form
          className="flex flex-col gap-6 desktop:order-1 desktop:col-span-3"
          onSubmit={submit}
          noValidate
        >
          <fieldset aria-labelledby={decisionLegendId} className="flex flex-col gap-3">
            <legend id={decisionLegendId} className="text-label text-text-secondary">
              {ruleEditorCopy.decision.legend}
            </legend>
            <div className="grid gap-2 phablet:grid-cols-3">
              {DECISIONS.map((value) => {
                const selected = decision === value;
                return (
                  <label
                    key={value}
                    className={cx(
                      "flex min-h-button-height cursor-pointer items-start gap-3 rounded-md border px-4 py-3",
                      selected
                        ? "border-dusk-500 bg-dusk-100 text-dusk-900"
                        : "border-border bg-surface text-text-primary hover:bg-surface-secondary",
                    )}
                  >
                    <input
                      type="radio"
                      name="decision"
                      value={value}
                      checked={selected}
                      disabled={pending || deleting}
                      onChange={() => {
                        setDecision(value);
                        markDirty();
                      }}
                      className="mt-1 size-4 accent-dusk-700"
                    />
                    <span className="flex flex-col gap-1">
                      <span className="text-label">{DECISION_LABEL[value]}</span>
                      <span className="text-caption">{DECISION_BODY[value]}</span>
                    </span>
                  </label>
                );
              })}
            </div>
          </fieldset>

          <div className="grid gap-5 phablet:grid-cols-2">
            <Field id={scopeSelectId} label={ruleEditorCopy.scope.label}>
              {(control) => (
                <Select
                  {...control}
                  name="scope"
                  value={currentScopeValue}
                  disabled={pending || deleting}
                  onChange={(event) => {
                    const next = parseScope(event.target.value);
                    setScopeType(next.scopeType);
                    setScopeRef(next.scopeId);
                    markDirty();
                  }}
                >
                  {options.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </Select>
              )}
            </Field>

            <fieldset className="flex flex-col gap-2">
              <legend className="text-label text-text-primary">
                {ruleEditorCopy.category.label}
              </legend>
              <div className="flex flex-wrap gap-2">
                {POLICY_CATEGORIES.map((value) => {
                  const selected = category === value;
                  return (
                    <button
                      key={value}
                      type="button"
                      aria-pressed={selected}
                      disabled={pending || deleting}
                      onClick={() => {
                        setCategory(value);
                        markDirty();
                      }}
                      className={cx(
                        "inline-flex min-h-button-height items-center rounded-full border px-4 text-label transition-colors duration-150 motion-reduce:transition-none",
                        selected
                          ? "border-dusk-500 bg-dusk-100 text-dusk-900"
                          : "border-border bg-surface text-text-secondary hover:bg-surface-secondary hover:text-text-primary",
                      )}
                    >
                      {categoryLabel(value)}
                    </button>
                  );
                })}
              </div>
              {category === "" ? (
                <p className="text-caption text-text-secondary">
                  {ruleEditorCopy.category.placeholder}
                </p>
              ) : null}
            </fieldset>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Button
              type="button"
              variant="secondary"
              disabled={pending || deleting}
              onClick={() => setGroupSheetOpen(true)}
            >
              {groupScopeCopy.newGroup}
            </Button>
            {Object.keys(scopes.groups).length === 0 ? (
              <p className="text-caption text-text-secondary">
                {groupScopeCopy.noGroups}
              </p>
            ) : null}
          </div>

          <Field
            id={spendId}
            label={ruleEditorCopy.spend.label}
            hint={
              optional(rule?.spendLimitCents) === undefined
                ? ruleEditorCopy.spend.hint
                : spend === ""
                  ? ruleEditorCopy.spend.removeHint
                  : ruleEditorCopy.spend.hint
            }
            {...(spendValid ? {} : { error: ruleEditorCopy.spend.error })}
          >
            {(control) => (
              <Input
                {...control}
                name="spendLimit"
                inputMode="numeric"
                pattern="[0-9]*"
                value={spend}
                disabled={pending || deleting}
                onChange={(event) => {
                  setSpend(event.target.value);
                  markDirty();
                }}
              />
            )}
          </Field>

          <div className="flex flex-col gap-3 border-t border-border pt-5">
            <div className="flex flex-col gap-1">
              <h2 className="font-display text-heading-2 text-text-primary">
                {ruleEditorCopy.quiet.heading}
              </h2>
              <p className="text-body text-text-secondary">{ruleEditorCopy.quiet.intro}</p>
              <p className="text-caption text-text-secondary">
                {ruleEditorCopy.quiet.timeZone(timeZone)}
              </p>
            </div>

            <div className="grid gap-5 phablet:grid-cols-2">
              <Field
                id={quietStartId}
                label={ruleEditorCopy.quiet.start}
                {...(startInvalid ? { error: ruleEditorCopy.quiet.invalid } : {})}
              >
                {(control) => (
                  <Input
                    {...control}
                    name="quietStart"
                    type="time"
                    value={quietStart}
                    disabled={pending || deleting}
                    onChange={(event) => {
                      setQuietStart(event.target.value);
                      markDirty();
                    }}
                  />
                )}
              </Field>
              <Field
                id={quietEndId}
                label={ruleEditorCopy.quiet.end}
                {...(endInvalid ? { error: ruleEditorCopy.quiet.invalid } : {})}
              >
                {(control) => (
                  <Input
                    {...control}
                    name="quietEnd"
                    type="time"
                    value={quietEnd}
                    disabled={pending || deleting}
                    onChange={(event) => {
                      setQuietEnd(event.target.value);
                      markDirty();
                    }}
                  />
                )}
              </Field>
            </div>
            <p className="text-caption text-text-secondary" aria-live="polite">
              {quiet.state === "not-set"
                ? ruleEditorCopy.quiet.notSet
                : quiet.state === "equal"
                  ? ruleEditorCopy.quiet.equal
                  : quiet.state === "overnight"
                    ? ruleEditorCopy.quiet.overnight
                    : quiet.state === "daytime"
                      ? ruleEditorCopy.quiet.daytime
                      : ruleEditorCopy.quiet.invalid}
            </p>
          </div>

          {conflict === undefined ? null : (
            <Alert tone="warning" title={ruleEditorCopy.conflict.title}>
              {ruleEditorCopy.conflict.body(
                scopeLabel(conflict, scopes),
                categoryLabel(conflict.actionCategory),
              )}
            </Alert>
          )}

          {saveConflict ? (
            <Alert tone="warning" title={ruleEditorCopy.conflictOnSave.title}>
              {ruleEditorCopy.conflictOnSave.body}
            </Alert>
          ) : null}

          {saveFailed ? (
            <Alert
              tone="error"
              title={ruleEditorCopy.errors.saveTitle}
              action={
                <Button variant="outline" type="submit" disabled={!canSave}>
                  {ruleEditorCopy.errors.retry}
                </Button>
              }
            >
              {ruleEditorCopy.errors.saveBody}
            </Alert>
          ) : null}

          {deleteFailed ? (
            <Alert tone="error">{ruleEditorCopy.errors.deleteTitle}</Alert>
          ) : null}

          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" isPending={pending} disabled={!canSave}>
              {pending ? ruleEditorCopy.saving : ruleEditorCopy.save}
            </Button>
            {rule === null ? null : (
              <Button
                type="button"
                variant="ghost"
                disabled={pending || deleting}
                onClick={() => {
                  setDeleteFailed(false);
                  setDeleteOpen(true);
                }}
              >
                {ruleEditorCopy.delete}
              </Button>
            )}
          </div>
        </form>
      </div>

      <GroupNameDialog
        open={groupSheetOpen}
        onClose={() => setGroupSheetOpen(false)}
        existing={Object.entries(scopes.groups).map(([id, name]) => ({ id, name }))}
        onCreate={onCreateGroup}
        online={online}
        onCreated={(group) => {
          setCreatedGroups((current) => [...current, { id: group.id, name: group.name }]);
          setScopeType("group");
          setScopeRef(group.id);
          setGroupSheetOpen(false);
          markDirty();
        }}
      />

      <Dialog
        open={deleteOpen}
        onClose={() => {
          if (!deleting) setDeleteOpen(false);
        }}
        title={ruleEditorCopy.deleteDialog.title}
        description={
          rule === null
            ? ruleEditorCopy.deleteDialog.title
            : ruleEditorCopy.deleteDialog.body(
                scopeLabel(rule, scopes),
                categoryLabel(rule.actionCategory),
              )
        }
        dismissLabel={ruleEditorCopy.deleteDialog.cancel}
        footer={
          <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-end">
            <Button
              variant="ghost"
              type="button"
              disabled={deleting}
              onClick={() => setDeleteOpen(false)}
            >
              {ruleEditorCopy.deleteDialog.cancel}
            </Button>
            <Button
              type="button"
              variant="destructive"
              isPending={deleting}
              disabled={!online || deleting}
              onClick={confirmDelete}
            >
              {deleting ? ruleEditorCopy.deleting : ruleEditorCopy.deleteDialog.confirm}
            </Button>
          </div>
        }
      />
    </div>
  );
}
