"use client";

import Link from "next/link";
import { useState } from "react";

import { Alert, Badge, Button, Card, EmptyState } from "../../../../components/primitives";
import buttonStyles from "../../../../components/primitives/button.module.css";
import { cx } from "../../../../lib/cn";

import { policyCopy } from "../copy";
import {
  categoryLabel,
  decisionLabel,
  decisionTone,
  defaultDecisionFor,
  formatRuleWindow,
  formatSpend,
  optional,
  POLICY_CATEGORIES,
  scopeLabel,
  type PolicyActionCategory,
  type PolicyRule,
  type ScopeNames,
} from "../format";
import { useOnline } from "../use-online";

export interface PolicyViewProps {
  rules: readonly PolicyRule[];
  names: ScopeNames;
  category?: PolicyActionCategory;
  locale: string;
  failed: boolean;
}

function ruleMeta(rule: PolicyRule, locale: string): string | undefined {
  const parts: string[] = [];
  const spend = optional(rule.spendLimitCents);
  if (spend !== undefined) {
    parts.push(policyCopy.row.spend(formatSpend(spend, locale)));
  }
  const window = formatRuleWindow(rule);
  parts.push(window === undefined ? policyCopy.row.noWindow : policyCopy.row.quiet(window));
  return parts.length === 0 ? undefined : parts.join(" · ");
}

/**
 * Screen 12: Policy.
 *
 * The default decision card owns the first view, because it tells the owner what happens without
 * any rule. The rows beneath are the owner's rules, including the four seeded account-wide rows;
 * each one opens the editor. The category tabs filter the rows only, so the default card stays a
 * stable reference while the list narrows.
 */
export function PolicyView({ rules, names, category, locale, failed }: PolicyViewProps) {
  const online = useOnline();
  const [activeCategory, setActiveCategory] = useState<PolicyActionCategory | undefined>(
    category,
  );
  const filtered =
    activeCategory === undefined
      ? rules
      : rules.filter((rule) => rule.actionCategory === activeCategory);

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16 tablet:pb-0">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex flex-col gap-2">
          <Link
            href="/settings"
            className="w-fit rounded-sm font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
          >
            {policyCopy.back}
          </Link>
          <h1 className="font-display text-display-2">{policyCopy.title}</h1>
          <p className="max-w-2xl font-body text-body text-text-secondary">
            {policyCopy.intro}
          </p>
        </div>
        {online ? (
          <Link
            href="/settings/policy/new"
            className={cx(buttonStyles.button, buttonStyles.secondary)}
          >
            {policyCopy.addRule}
          </Link>
        ) : (
          <Button type="button" variant="secondary" disabled>
            {policyCopy.addRule}
          </Button>
        )}
      </header>

      {online ? null : (
        <Alert tone="warning" title={policyCopy.offline.title}>
          {policyCopy.offline.body}
        </Alert>
      )}

      {failed ? (
        <Alert
          tone="danger"
          title={policyCopy.errors.title}
          action={
            <Link
              href="/settings/policy"
              className="rounded-sm font-body text-label text-dusk-700 underline underline-offset-4"
            >
              {policyCopy.errors.retry}
            </Link>
          }
        >
          {policyCopy.errors.body}
        </Alert>
      ) : (
        <>
          <Card>
            <section aria-labelledby="default-policy-heading" className="flex flex-col gap-3">
              <div>
                <h2 id="default-policy-heading" className="font-display text-heading-2">
                  {policyCopy.defaults.heading}
                </h2>
                <p className="mt-1 font-body text-body text-text-secondary">
                  {policyCopy.defaults.body}
                </p>
              </div>
              <ul className="grid gap-2 tablet:grid-cols-2">
                {POLICY_CATEGORIES.map((item) => {
                  const decision = defaultDecisionFor(rules, item);
                  return (
                    <li
                      key={item}
                      className="flex items-center justify-between gap-3 rounded-sm bg-surface px-3 py-2"
                    >
                      <span className="font-body text-label font-medium text-text-primary">
                        {categoryLabel(item)}
                      </span>
                      <Badge tone={decisionTone(decision)}>{decisionLabel(decision)}</Badge>
                    </li>
                  );
                })}
              </ul>
            </section>
          </Card>

          <div
            role="group"
            aria-label={policyCopy.filterLabel}
            className="flex flex-wrap gap-1"
          >
            <button
              type="button"
              aria-pressed={activeCategory === undefined}
              onClick={() => setActiveCategory(undefined)}
              className={cx(
                "flex min-h-12 items-center rounded-md px-3 py-2 font-body text-label transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none",
                activeCategory === undefined
                  ? "bg-dusk-100 font-medium text-dusk-900"
                  : "text-text-secondary hover:bg-ink-200 hover:text-text-primary",
              )}
            >
              {policyCopy.filterAll}
            </button>
            {POLICY_CATEGORIES.map((item) => (
              <button
                key={item}
                type="button"
                aria-pressed={activeCategory === item}
                onClick={() => setActiveCategory(item)}
                className={cx(
                  "flex min-h-12 items-center rounded-md px-3 py-2 font-body text-label transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none",
                  activeCategory === item
                    ? "bg-dusk-100 font-medium text-dusk-900"
                    : "text-text-secondary hover:bg-ink-200 hover:text-text-primary",
                )}
              >
                {categoryLabel(item)}
              </button>
            ))}
          </div>

          {rules.length === 0 ? (
            <EmptyState
              title={policyCopy.empty.title}
              action={
                online ? (
                  <Link
                    href="/settings/policy/new"
                    className={cx(buttonStyles.button, buttonStyles.primary)}
                  >
                    {policyCopy.empty.action}
                  </Link>
                ) : (
                  <Button type="button" variant="primary" disabled>
                    {policyCopy.empty.action}
                  </Button>
                )
              }
            >
              {policyCopy.empty.body}
            </EmptyState>
          ) : filtered.length === 0 ? (
            <EmptyState
              title={policyCopy.filteredEmpty.title}
              action={
                <Button
                  type="button"
                  variant="primary"
                  onClick={() => setActiveCategory(undefined)}
                >
                  {policyCopy.filteredEmpty.action}
                </Button>
              }
            >
              {policyCopy.filteredEmpty.body}
            </EmptyState>
          ) : (
            <section aria-labelledby="rules-heading" className="flex flex-col gap-3">
              <h2 id="rules-heading" className="font-display text-heading-2">
                {policyCopy.rulesHeading}
              </h2>
              <ul className="flex flex-col gap-2">
                {filtered.map((rule) => {
                  const scope = scopeLabel(rule, names);
                  const summary = `${scope} · ${categoryLabel(rule.actionCategory)} · ${decisionLabel(rule.decision)}`;
                  const meta = ruleMeta(rule, locale);
                  const openLabel = meta === undefined ? summary : `${summary} · ${meta}`;
                  const body = (
                    <>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-body text-label font-medium text-text-primary">
                          {scope}
                        </span>
                        <span aria-hidden="true" className="text-text-secondary">
                          ·
                        </span>
                        <span className="font-body text-body text-text-secondary">
                          {categoryLabel(rule.actionCategory)}
                        </span>
                        <Badge tone={decisionTone(rule.decision)}>
                          {decisionLabel(rule.decision)}
                        </Badge>
                      </div>
                      {meta === undefined ? null : (
                        <p className="font-body text-caption text-text-secondary">{meta}</p>
                      )}
                    </>
                  );

                  return (
                    <li key={rule.id}>
                      {online ? (
                        <Link
                          href={`/settings/policy/${encodeURIComponent(rule.id)}`}
                          aria-label={policyCopy.row.open(openLabel)}
                          className="flex min-h-12 flex-col justify-center gap-1 rounded-md border border-border px-4 py-3 transition-colors hover:bg-ink-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none"
                        >
                          {body}
                        </Link>
                      ) : (
                        <div className="flex min-h-12 flex-col justify-center gap-1 rounded-md border border-border px-4 py-3">
                          {body}
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
