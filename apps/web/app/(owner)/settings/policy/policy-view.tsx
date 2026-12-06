"use client";

import Link from "next/link";
import { useEffect, useId, useState } from "react";

import { Alert } from "@/components/primitives/alert";
import { Badge } from "@/components/primitives/badge";
import { Button, ButtonLink } from "@/components/primitives/button";
import { EmptyState } from "@/components/primitives/empty-state";
import { focusRing } from "@/components/primitives/focus";
import { Icon, type IconName } from "@/components/primitives/icon";
import { cx } from "@/lib/cn";

import { ScreenHeader } from "../screen-header";
import { policyCopy } from "../copy";
import { useOnline } from "../use-online";
import {
  POLICY_CATEGORIES,
  categoryLabel,
  decisionLabel,
  decisionTone,
  defaultDecisionFor,
  formatRuleWindow,
  formatSpend,
  scopeLabel,
  type PolicyActionCategory,
  type PolicyDecision,
  type PolicyRule,
  type ScopeNames,
} from "../format";

export interface PolicyViewProps {
  readonly rules: readonly PolicyRule[];
  readonly scopes: ScopeNames;
  readonly locale: string;
  readonly notice?: "saved" | "deleted" | null;
}

const DECISION_ICONS: Readonly<Record<PolicyDecision, IconName>> = {
  allow: "check-circle",
  ask: "info",
  block: "alert",
};

function RuleRow({
  rule,
  scopes,
  locale,
  online,
}: {
  readonly rule: PolicyRule;
  readonly scopes: ScopeNames;
  readonly locale: string;
  readonly online: boolean;
}) {
  const spend = rule.spendLimitCents;
  const quiet = formatRuleWindow(rule);
  const body = (
    <>
      <span className="flex min-w-0 flex-1 flex-col gap-1">
        <span className="text-body text-text-primary">
          {categoryLabel(rule.actionCategory)}
          <span className="text-text-secondary"> · {scopeLabel(rule, scopes)}</span>
        </span>
        {spend === undefined && quiet === undefined ? null : (
          <span className="flex flex-wrap gap-x-3 gap-y-1 text-caption text-text-secondary">
            {spend === undefined ? null : (
              <span>{policyCopy.row.spend(formatSpend(spend, locale))}</span>
            )}
            {quiet === undefined ? null : (
              <span>{policyCopy.row.quiet(quiet)}</span>
            )}
          </span>
        )}
      </span>
      <Badge tone={decisionTone(rule.decision)}>{decisionLabel(rule.decision)}</Badge>
    </>
  );

  if (!online) {
    return (
      <li>
        <div
          aria-disabled="true"
          className="flex items-center gap-4 border-t border-border px-3 py-4 opacity-60"
        >
          {body}
        </div>
      </li>
    );
  }

  return (
    <li>
      <Link
        href={`/settings/policy/${rule.id}`}
        className={cx(
          "flex min-h-button-height items-center gap-4 border-t border-border px-3 py-4 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
          focusRing,
        )}
      >
        {body}
      </Link>
    </li>
  );
}

/**
 * Screen 12: the default decision per action category owns the screen; filtering, the rule list,
 * and the add action stay quieter.
 *
 * The account-wide rules seed the default card. Custom rules are everything narrower, so a new
 * account reads as "only defaults apply" without mistaking the seeded rules for custom work.
 */
export function PolicyView({ rules, scopes, locale, notice = null }: PolicyViewProps) {
  const rulesHeadingId = useId();
  const defaultsHeadingId = useId();
  const online = useOnline();
  const [filter, setFilter] = useState<PolicyActionCategory | null>(null);
  const [noticeVisible, setNoticeVisible] = useState(notice !== null);

  useEffect(() => {
    if (notice !== null) setNoticeVisible(true);
  }, [notice]);

  const customRules = rules.filter((rule) => rule.scopeType !== "global");
  const visibleRules =
    filter === null
      ? customRules
      : customRules.filter((rule) => rule.actionCategory === filter);

  const filters: readonly { value: PolicyActionCategory | null; label: string }[] = [
    { value: null, label: policyCopy.filterAll },
    ...POLICY_CATEGORIES.map((category) => ({
      value: category,
      label: categoryLabel(category),
    })),
  ];

  return (
    <div className="flex flex-col gap-8">
      <ScreenHeader
        backHref="/settings"
        backLabel={policyCopy.back}
        title={policyCopy.title}
        intro={policyCopy.intro}
      />

      {online ? null : (
        <Alert tone="warning" title={policyCopy.offline.title}>
          {policyCopy.offline.body}
        </Alert>
      )}

      {noticeVisible && notice !== null ? (
        <Alert
          tone="success"
          action={
            <Button variant="ghost" type="button" onClick={() => setNoticeVisible(false)}>
              {policyCopy.success.dismiss}
            </Button>
          }
        >
          {notice === "deleted" ? policyCopy.success.deleted : policyCopy.success.saved}
        </Alert>
      ) : null}

      <div className="grid items-start gap-8 desktop:grid-cols-9">
        <section
          aria-labelledby={defaultsHeadingId}
          className="rounded-lg border border-border bg-surface-secondary p-5 desktop:col-span-5 desktop:p-6"
        >
          <h2 id={defaultsHeadingId} className="font-display text-heading-1 text-text-primary">
            {policyCopy.defaults.heading}
          </h2>
          <p className="mt-2 text-body text-text-secondary">{policyCopy.defaults.body}</p>
          <ul aria-labelledby={defaultsHeadingId} className="mt-5 flex flex-col">
            {POLICY_CATEGORIES.map((category, index) => {
              const decision = defaultDecisionFor(rules, category);
              const globalRule = rules.find(
                (rule) =>
                  rule.scopeType === "global" && rule.actionCategory === category,
              );
              const row = (
                <>
                  <span className="text-body text-text-secondary">
                    {categoryLabel(category)}
                  </span>
                  <span className="flex items-center gap-2">
                    <Icon
                      name={DECISION_ICONS[decision]}
                      className={
                        decision === "allow"
                          ? "text-sage-700"
                          : decision === "ask"
                            ? "text-clay-700"
                            : "text-crimson-700"
                      }
                    />
                    <span className="font-display text-heading-2 text-text-primary">
                      {decisionLabel(decision)}
                    </span>
                    {globalRule === undefined || !online ? null : (
                      <Icon
                        name="chevron-left"
                        size="sm"
                        className="rotate-180 text-text-secondary"
                      />
                    )}
                  </span>
                </>
              );
              const cellClassName = cx(
                "flex min-h-button-height items-center justify-between gap-4 py-4",
                index === 0 ? "pt-0" : "border-t border-border",
                index === POLICY_CATEGORIES.length - 1 ? "pb-0" : "",
              );
              return (
                <li key={category}>
                  {globalRule === undefined || !online ? (
                    <div className={cellClassName}>{row}</div>
                  ) : (
                    <Link
                      href={`/settings/policy/${globalRule.id}`}
                      className={cx(
                        cellClassName,
                        "rounded-md transition-colors duration-150 motion-reduce:transition-none hover:bg-surface",
                        focusRing,
                      )}
                    >
                      {row}
                    </Link>
                  )}
                </li>
              );
            })}
          </ul>
        </section>

        <section
          aria-labelledby={rulesHeadingId}
          className="flex flex-col gap-4 desktop:col-span-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id={rulesHeadingId} className="font-display text-heading-1 text-text-primary">
              {policyCopy.rulesHeading}
            </h2>
            {online ? (
              <ButtonLink href="/settings/policy/new" variant="secondary">
                {policyCopy.addRule}
              </ButtonLink>
            ) : (
              <Button variant="secondary" type="button" disabled>
                {policyCopy.addRule}
              </Button>
            )}
          </div>

          {customRules.length === 0 ? (
            <EmptyState
              headingLevel={3}
              title={policyCopy.empty.title}
              body={policyCopy.empty.body}
              action={
                online ? (
                  <ButtonLink href="/settings/policy/new" variant="secondary">
                    {policyCopy.empty.action}
                  </ButtonLink>
                ) : (
                  <Button variant="secondary" type="button" disabled>
                    {policyCopy.empty.action}
                  </Button>
                )
              }
            />
          ) : (
            <>
              <div
                role="group"
                aria-label={policyCopy.filterLabel}
                className="flex flex-wrap gap-1"
              >
                {filters.map((option) => {
                  const selected = filter === option.value;
                  return (
                    <button
                      key={option.value ?? "all"}
                      type="button"
                      aria-pressed={selected}
                      onClick={() => setFilter(option.value)}
                      className={cx(
                        "inline-flex min-h-button-height items-center rounded-full px-4 text-label transition-colors duration-150 motion-reduce:transition-none",
                        focusRing,
                        selected
                          ? "bg-dusk-100 text-dusk-900"
                          : "text-text-secondary hover:bg-surface-secondary hover:text-text-primary",
                      )}
                    >
                      {option.label}
                    </button>
                  );
                })}
              </div>

              {visibleRules.length === 0 ? (
                <EmptyState
                  headingLevel={3}
                  title={policyCopy.filteredEmpty.title}
                  body={policyCopy.filteredEmpty.body}
                  action={
                    <Button variant="secondary" type="button" onClick={() => setFilter(null)}>
                      {policyCopy.filteredEmpty.action}
                    </Button>
                  }
                />
              ) : (
                <ul className="flex flex-col">
                  {visibleRules.map((rule) => (
                    <RuleRow
                      key={rule.id}
                      rule={rule}
                      scopes={scopes}
                      locale={locale}
                      online={online}
                    />
                  ))}
                </ul>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
