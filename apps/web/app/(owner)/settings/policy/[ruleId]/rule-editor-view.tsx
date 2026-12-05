"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import {
  Alert,
  Button,
  Card,
  Dialog,
  SelectField,
  TextField,
} from "../../../../../components/primitives";
import { cx } from "../../../../../lib/cn";
import { useTelemetry } from "../../../../../lib/telemetry";

import { ruleEditorCopy } from "../../copy";
import {
  categoryLabel,
  decisionLabel,
  formatSpend,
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
import { deleteRuleAction, saveRuleAction } from "../rule-actions";

const DECISIONS: readonly PolicyDecision[] = ["allow", "ask", "block"];

interface ScopeOption {
  value: string;
  label: string;
}

function scopeValue(type: PolicyScopeType, id: string | null | undefined): string {
  if (type === "global") return "global";
  if (type === "category") return "category";
  return `${type}:${id ?? ""}`;
}

function parseScope(value: string): { type: PolicyScopeType; id: string | null } {
  if (value === "global") return { type: "global", id: null };
  if (value === "category") return { type: "category", id: null };
  const [kind, id] = value.split(":", 2);
  if (kind === "group" && id !== undefined) return { type: "group", id };
  return { type: "relationship", id: id === undefined || id.length === 0 ? null : id };
}

function initialScope(rule: PolicyRule | undefined): string {
  if (rule === undefined) return "global";
  return scopeValue(rule.scopeType, optional(rule.scopeId));
}

export interface RuleEditorViewProps {
  rule?: PolicyRule;
  /** `missing` is a 404 for an existing id; `error` is a failed read. */
  loadError?: "missing" | "error";
  rules: readonly PolicyRule[];
  friendships: readonly { id: string; name: string }[];
  groups: readonly { id: string; name: string }[];
  locale: string;
  timeZone: string;
}

/**
 * Screen 13: the rule editor.
 *
 * The decision control and the summary beneath it share the first view; the summary is the live
 * answer to "what will this rule do". The quiet-hours note and the field errors are derived from
 * the pair, never from the last edited field, so the four declared quiet states cannot drift.
 */
export function RuleEditorView({
  rule,
  loadError,
  rules,
  friendships,
  groups,
  locale,
  timeZone,
}: RuleEditorViewProps) {
  const router = useRouter();
  const pathname = usePathname();
  const telemetry = useTelemetry();

  const [scopeSelection, setScopeSelection] = useState(initialScope(rule));
  const [category, setCategory] = useState<PolicyActionCategory | "">(
    rule?.actionCategory ?? "",
  );
  const [decision, setDecision] = useState<PolicyDecision>(rule?.decision ?? "ask");
  const initialSpend = optional(rule?.spendLimitCents);
  const [spend, setSpend] = useState(
    initialSpend === undefined ? "" : String(initialSpend),
  );
  const [quietStart, setQuietStart] = useState(rule?.quietStart ?? "");
  const [quietEnd, setQuietEnd] = useState(rule?.quietEnd ?? "");
  const [error, setError] = useState<string | undefined>();
  const [conflictOnSave, setConflictOnSave] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteError, setDeleteError] = useState<string | undefined>();
  const [pending, startSave] = useTransition();
  const [deletePending, startDelete] = useTransition();

  const scope = parseScope(scopeSelection);
  const names: ScopeNames = {
    friendships: Object.fromEntries(friendships.map((friend) => [friend.id, friend.name])),
    groups: Object.fromEntries(groups.map((group) => [group.id, group.name])),
  };

  const options: ScopeOption[] = [
    { value: "global", label: ruleEditorCopy.scope.options.global },
  ];
  if (rule?.scopeType === "category") {
    options.push({ value: "category", label: ruleEditorCopy.scope.options.category });
  }
  for (const friend of friendships) {
    options.push({
      value: `relationship:${friend.id}`,
      label: ruleEditorCopy.scope.friendOption(friend.name),
    });
  }
  for (const group of groups) {
    options.push({
      value: `group:${group.id}`,
      label: ruleEditorCopy.scope.groupOption(group.name),
    });
  }
  const ruleScopeId = optional(rule?.scopeId);
  if (
    rule !== undefined &&
    ruleScopeId !== undefined &&
    ((rule.scopeType === "relationship" && names.friendships[ruleScopeId] === undefined) ||
      (rule.scopeType === "group" && names.groups[ruleScopeId] === undefined))
  ) {
    options.push({
      value: scopeValue(rule.scopeType, ruleScopeId),
      label: ruleEditorCopy.scope.removedOption,
    });
  }
  if (!options.some((option) => option.value === scopeSelection)) {
    options.push({ value: scopeSelection, label: ruleEditorCopy.scope.removedOption });
  }

  const quiet = quietWindow(quietStart, quietEnd);
  const quietInvalid = quiet.state === "invalid";
  const spendNumber = spend.trim().length === 0 ? null : Number(spend.trim());
  const spendInvalid =
    spendNumber !== null && (!Number.isSafeInteger(spendNumber) || spendNumber < 0);
  const spendClearing = spendNumber === null && optional(rule?.spendLimitCents) !== undefined;
  const categoryMissing = category === "";
  const scopeMissing =
    (scope.type === "relationship" || scope.type === "group") && scope.id === null;
  const canSave =
    !categoryMissing &&
    !spendInvalid &&
    !spendClearing &&
    !quietInvalid &&
    !scopeMissing &&
    !pending;

  const conflict =
    category === ""
      ? undefined
      : moreSpecificRule(rules, {
          id: rule?.id ?? "",
          scopeType: scope.type,
          actionCategory: category,
        });

  const scopeSummary =
    scope.type === "global"
      ? ruleEditorCopy.summary.scopeGlobal
      : scope.type === "category"
        ? ruleEditorCopy.summary.scopeCategory(
            category === "" ? ruleEditorCopy.category.label : categoryLabel(category),
          )
        : scope.type === "relationship"
          ? ruleEditorCopy.summary.scopeFriend(
              scope.id === null
                ? ruleEditorCopy.scope.removedOption
                : (names.friendships[scope.id] ?? ruleEditorCopy.scope.removedOption),
            )
          : ruleEditorCopy.summary.scopeGroup(
              scope.id === null
                ? ruleEditorCopy.scope.removedOption
                : (names.groups[scope.id] ?? ruleEditorCopy.scope.removedOption),
            );

  const summary =
    category === ""
      ? ruleEditorCopy.summary.choose
      : [
          scopeSummary,
          ruleEditorCopy.summary.decision(decisionLabel(decision), categoryLabel(category)),
          ...(spendNumber === null || spendInvalid
            ? []
            : [ruleEditorCopy.summary.spend(formatSpend(spendNumber, locale))]),
          quiet.window === undefined
            ? quiet.state === "invalid"
              ? ruleEditorCopy.summary.quietInvalid
              : ruleEditorCopy.summary.noWindow
            : ruleEditorCopy.summary.quiet(quiet.window),
        ].join(" · ");

  const quietNote = (() => {
    if (quiet.state === "not-set") return ruleEditorCopy.quiet.notSet;
    if (quiet.state === "equal") return ruleEditorCopy.quiet.equal;
    if (quiet.state === "overnight") return ruleEditorCopy.quiet.overnight;
    if (quiet.state === "daytime") return ruleEditorCopy.quiet.daytime;
    return ruleEditorCopy.quiet.invalid;
  })();

  const reauthenticate = () => {
    router.push(`/welcome?next=${encodeURIComponent(pathname)}`);
  };

  const hadQuietWindow =
    optional(rule?.quietStart) !== undefined || optional(rule?.quietEnd) !== undefined;
  const clearingQuiet = quiet.state === "not-set" && hadQuietWindow;

  const submit = () => {
    const activeCategory = category;
    if (!canSave || activeCategory === "") return;
    setError(undefined);
    setConflictOnSave(false);

    startSave(async () => {
      const result = await saveRuleAction({
        ruleId: rule?.id ?? null,
        scopeType: scope.type,
        scopeId: scope.id,
        actionCategory: activeCategory,
        decision,
        spendLimitCents: spendInvalid ? null : spendNumber,
        quietStart: quiet.state === "invalid" || quiet.state === "not-set" ? null : quietStart,
        quietEnd: quiet.state === "invalid" || quiet.state === "not-set" ? null : quietEnd,
        clearQuietWindow: clearingQuiet,
      });

      if (result.ok) {
        telemetry.dispatch("policy_rule_changed", {
          actionCategory: activeCategory,
          decision,
          scopeType: scope.type,
        });
        router.push("/settings/policy");
        router.refresh();
        return;
      }
      if (result.code === "unauthenticated") {
        reauthenticate();
        return;
      }
      if (result.code === "conflict") {
        setConflictOnSave(true);
        return;
      }
      setError(ruleEditorCopy.errors.saveTitle);
    });
  };

  const confirmDelete = () => {
    if (rule === undefined) return;
    setDeleteError(undefined);
    startDelete(async () => {
      const result = await deleteRuleAction(rule.id);
      if (result.ok) {
        telemetry.dispatch("policy_rule_changed", {
          actionCategory: rule.actionCategory,
          decision: rule.decision,
          scopeType: rule.scopeType,
        });
        router.push("/settings/policy");
        router.refresh();
        return;
      }
      if (result.code === "unauthenticated") {
        reauthenticate();
        return;
      }
      setDeleteError(ruleEditorCopy.errors.deleteTitle);
    });
  };

  const header = (
    <header className="flex flex-col gap-2">
      <Link
        href="/settings/policy"
        className="w-fit rounded-sm font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
      >
        {ruleEditorCopy.back}
      </Link>
      <h1 className="font-display text-display-2">
        {rule === undefined
          ? ruleEditorCopy.newTitle
          : `${categoryLabel(rule.actionCategory)} rule`}
      </h1>
      <p className="max-w-2xl font-body text-body text-text-secondary">
        {ruleEditorCopy.intro}
      </p>
    </header>
  );

  if (loadError !== undefined) {
    return (
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
        {header}
        <Alert
          tone="danger"
          title={
            loadError === "missing"
              ? ruleEditorCopy.errors.missingTitle
              : ruleEditorCopy.errors.loadTitle
          }
          action={
            <Link
              href="/settings/policy"
              className="rounded-sm font-body text-label text-dusk-700 underline underline-offset-4"
            >
              {ruleEditorCopy.back}
            </Link>
          }
        >
          {loadError === "missing"
            ? ruleEditorCopy.errors.missingBody
            : ruleEditorCopy.errors.loadBody}
        </Alert>
      </div>
    );
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
      {header}

      {conflict === undefined ? null : (
        <Alert tone="warning" title={ruleEditorCopy.conflict.title}>
          {ruleEditorCopy.conflict.body(scopeLabel(conflict, names), categoryLabel(conflict.actionCategory))}
        </Alert>
      )}

      <Card>
        <form
          className="flex flex-col gap-5"
          onSubmit={(event) => {
            event.preventDefault();
            submit();
          }}
        >
          <div className="grid gap-4 tablet:grid-cols-2">
            <SelectField
              label={ruleEditorCopy.scope.label}
              value={scopeSelection}
              disabled={pending}
              onChange={(event) => setScopeSelection(event.target.value)}
            >
              {options.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </SelectField>

            <SelectField
              label={ruleEditorCopy.category.label}
              value={category}
              disabled={pending}
              onChange={(event) => {
                const value = event.target.value;
                setCategory(value === "" ? "" : (value as PolicyActionCategory));
                setConflictOnSave(false);
              }}
            >
              <option value="">{ruleEditorCopy.category.placeholder}</option>
              <option value="messaging">{categoryLabel("messaging")}</option>
              <option value="scheduling">{categoryLabel("scheduling")}</option>
              <option value="purchases">{categoryLabel("purchases")}</option>
              <option value="data_sharing">{categoryLabel("data_sharing")}</option>
            </SelectField>
          </div>

          <fieldset className="flex flex-col gap-2">
            <legend className="font-body text-label font-medium text-text-primary">
              {ruleEditorCopy.decision.legend}
            </legend>
            <div className="grid gap-2 tablet:grid-cols-3">
              {DECISIONS.map((option) => {
                const selected = decision === option;
                const label =
                  option === "allow"
                    ? ruleEditorCopy.decision.allow
                    : option === "ask"
                      ? ruleEditorCopy.decision.ask
                      : ruleEditorCopy.decision.block;
                const body =
                  option === "allow"
                    ? ruleEditorCopy.decision.allowBody
                    : option === "ask"
                      ? ruleEditorCopy.decision.askBody
                      : ruleEditorCopy.decision.blockBody;
                return (
                  <label
                    key={option}
                    className={cx(
                      "flex min-h-12 cursor-pointer flex-col gap-1 rounded-md border px-3 py-2 transition-colors motion-reduce:transition-none",
                      selected
                        ? "border-dusk-500 bg-dusk-100"
                        : "border-border hover:bg-ink-200",
                    )}
                  >
                    <span className="flex items-center gap-2">
                      <input
                        type="radio"
                        name="decision"
                        value={option}
                        checked={selected}
                        disabled={pending}
                        onChange={() => setDecision(option)}
                        className="h-icon-sm w-icon-sm accent-dusk-700"
                      />
                      <span className="font-body text-label font-medium text-text-primary">
                        {label}
                      </span>
                    </span>
                    <span className="font-body text-caption text-text-secondary">{body}</span>
                  </label>
                );
              })}
            </div>
          </fieldset>

          <div
            aria-live="polite"
            className="rounded-md border border-dusk-300 bg-dusk-100 p-4"
          >
            <p className="font-body text-label font-medium text-dusk-700">
              {ruleEditorCopy.summaryLabel}
            </p>
            <p className="mt-1 font-body text-body-lg text-text-primary">{summary}</p>
          </div>

          <TextField
            label={ruleEditorCopy.spend.label}
            type="number"
            inputMode="numeric"
            min={0}
            step={1}
            value={spend}
            disabled={pending}
            hint={ruleEditorCopy.spend.hint}
            error={
              spendClearing
                ? ruleEditorCopy.spend.removeHint
                : spendInvalid
                  ? ruleEditorCopy.spend.error
                  : undefined
            }
            onChange={(event) => setSpend(event.target.value)}
          />

          <fieldset className="flex flex-col gap-3">
            <legend className="font-body text-heading-2 font-display">
              {ruleEditorCopy.quiet.heading}
            </legend>
            <p className="font-body text-caption text-text-secondary">
              {ruleEditorCopy.quiet.intro} {ruleEditorCopy.quiet.timeZone(timeZone)}
            </p>
            <div className="grid gap-4 tablet:grid-cols-2">
              <TextField
                label={ruleEditorCopy.quiet.start}
                type="time"
                value={quietStart}
                disabled={pending}
                error={quietInvalid ? ruleEditorCopy.quiet.invalid : undefined}
                onChange={(event) => setQuietStart(event.target.value)}
              />
              <TextField
                label={ruleEditorCopy.quiet.end}
                type="time"
                value={quietEnd}
                disabled={pending}
                error={quietInvalid ? ruleEditorCopy.quiet.invalid : undefined}
                onChange={(event) => setQuietEnd(event.target.value)}
              />
            </div>
            {quietInvalid ? null : (
              <p className="font-body text-caption text-text-secondary">{quietNote}</p>
            )}
          </fieldset>

          {conflictOnSave ? (
            <Alert tone="warning" title={ruleEditorCopy.conflictOnSave.title}>
              {ruleEditorCopy.conflictOnSave.body}
            </Alert>
          ) : null}

          {error === undefined ? null : (
            <Alert
              tone="danger"
              title={error}
              action={
                <Button type="button" variant="outline" onClick={submit} disabled={!canSave}>
                  {ruleEditorCopy.errors.retry}
                </Button>
              }
            >
              {ruleEditorCopy.errors.saveBody}
            </Alert>
          )}

          <div className="flex flex-wrap gap-2">
            <Button type="submit" variant="primary" loading={pending} disabled={!canSave}>
              {pending ? ruleEditorCopy.saving : ruleEditorCopy.save}
            </Button>
            {rule === undefined ? null : (
              <Button
                type="button"
                variant="outline"
                className="text-crimson-700"
                disabled={pending}
                onClick={() => {
                  setDeleteError(undefined);
                  setDeleteOpen(true);
                }}
              >
                {ruleEditorCopy.delete}
              </Button>
            )}
          </div>
        </form>
      </Card>

      {deleteOpen ? (
      <Dialog
        open={deleteOpen}
        className="m-auto"
        onClose={() => {
          if (!deletePending) setDeleteOpen(false);
        }}
        title={ruleEditorCopy.deleteDialog.title}
        footer={
          <>
            <Button
              type="button"
              variant="ghost"
              disabled={deletePending}
              onClick={() => setDeleteOpen(false)}
            >
              {ruleEditorCopy.deleteDialog.cancel}
            </Button>
            <Button
              type="button"
              variant="destructive"
              loading={deletePending}
              onClick={confirmDelete}
            >
              {deletePending ? ruleEditorCopy.deleting : ruleEditorCopy.deleteDialog.confirm}
            </Button>
          </>
        }
      >
        <p>
          {ruleEditorCopy.deleteDialog.body(
            rule === undefined ? ruleEditorCopy.scope.options.global : scopeLabel(rule, names),
            rule === undefined
              ? ruleEditorCopy.category.label
              : categoryLabel(rule.actionCategory),
          )}
        </p>
        {deleteError === undefined ? null : (
          <Alert tone="danger" title={deleteError} className="mt-3" />
        )}
      </Dialog>
      ) : null}
    </div>
  );
}
