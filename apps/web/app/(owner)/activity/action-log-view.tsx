import Link from "next/link";

import {
  Alert,
  Badge,
  ButtonLink,
  Card,
  EmptyState,
  Field,
  Icon,
  Input,
  buttonClassName,
} from "../../../components/primitives";
import { focusRing } from "../../../components/primitives/focus";
import { cx } from "../../../lib/cn";

import {
  ACTIVITY_RANGE_PRESETS,
  activityHref,
  rangeDescription,
  type ActionCategory,
  type ActionRowData,
  type ActivityRange,
} from "./format";
import type { ActivityStatusFilter, SortOrder } from "./format";
import { ActivityHeader } from "./activity-header";
import { actionLogCopy } from "./copy";
import { OfflineNotice, RetryButton } from "../home/notices";

export interface ActionLogViewProps {
  readonly latest: ActionRowData | null;
  readonly rows: readonly ActionRowData[];
  readonly statusFilter: ActivityStatusFilter;
  readonly category: ActionCategory | null;
  readonly sort: SortOrder;
  readonly range: ActivityRange;
  readonly q: string;
  readonly locale: string;
  readonly cursor: string | null;
  readonly nextCursor: string | null;
  readonly loadError: boolean;
  readonly empty: boolean;
  readonly noMatch: boolean;
}

/** The filter state every link and form on the screen carries forward. */
interface AppliedFilters {
  readonly status: ActivityStatusFilter;
  readonly category: ActionCategory | null;
  readonly sort: SortOrder;
  readonly range: ActivityRange;
  readonly q: string;
}

/**
 * Carries the filters a form does not edit into its GET submission, so the search form and the date
 * form each change one thing and keep the rest of the view (Screen 15 → Date range filter).
 */
function FilterHiddenInputs({
  filters,
  includeRangeDates = true,
  includeQuery = true,
}: {
  readonly filters: AppliedFilters;
  readonly includeRangeDates?: boolean;
  /** False in the search form, whose visible field already submits `q` once. */
  readonly includeQuery?: boolean;
}) {
  return (
    <>
      {filters.status === "all" ? null : (
        <input type="hidden" name="status" value={filters.status} />
      )}
      {filters.category === null ? null : (
        <input type="hidden" name="category" value={filters.category} />
      )}
      {filters.sort === "newest" ? null : (
        <input type="hidden" name="sort" value={filters.sort} />
      )}
      {filters.range.preset === "all" ? null : (
        <input type="hidden" name="range" value={filters.range.preset} />
      )}
      {includeRangeDates && filters.range.preset === "custom" && filters.range.from !== null ? (
        <input type="hidden" name="from" value={filters.range.from} />
      ) : null}
      {includeRangeDates && filters.range.preset === "custom" && filters.range.to !== null ? (
        <input type="hidden" name="to" value={filters.range.to} />
      ) : null}
      {includeQuery && filters.q.length > 0 ? (
        <input type="hidden" name="q" value={filters.q} />
      ) : null}
    </>
  );
}

interface FilterLinkProps {
  readonly href: string;
  readonly active: boolean;
  readonly children: string;
}

function FilterLink({ href, active, children }: FilterLinkProps) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={buttonClassName(active ? "secondary" : "ghost")}
    >
      {children}
    </Link>
  );
}

function LatestAction({ action }: { readonly action: ActionRowData }) {
  return (
    <Card className="flex flex-col gap-4 border-dusk-300 p-5 tablet:p-6 desktop:p-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Badge tone={action.statusTone} className="px-3 py-2 text-label">
          {action.statusLabel}
        </Badge>
        <p className="font-mono text-caption text-text-secondary">
          {actionLogCopy.latestLabel}
        </p>
      </div>

      <Link
        href={action.href}
        className={cx("w-fit rounded-sm", focusRing)}
      >
        <h2 className="max-w-3xl font-display text-display-2 text-text-primary">
          {action.description}
        </h2>
      </Link>

      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <Badge tone={action.riskTone}>{action.riskLabel}</Badge>
        {action.edited ? <Badge tone="accent">{actionLogCopy.edited}</Badge> : null}
        <span className="text-caption text-text-secondary">{action.categoryLabel}</span>
        <span className="text-caption text-text-secondary">{action.serviceLabel}</span>
        <span className="font-mono text-caption text-text-primary">{action.costLabel}</span>
        <time dateTime={action.timeIso} className="font-mono text-caption text-text-secondary">
          {action.timeLabel}
        </time>
      </div>
    </Card>
  );
}

function ActionRow({ action }: { readonly action: ActionRowData }) {
  return (
    <li>
      <Link
        href={action.href}
        aria-label={actionLogCopy.rows.open(action.statusLabel, action.description)}
        className={cx(
          "group flex items-start justify-between gap-4 border-b border-border py-4 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
          focusRing,
        )}
      >
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={action.statusTone}>{action.statusLabel}</Badge>
            <span className="text-caption text-text-secondary">{action.categoryLabel}</span>
            {action.edited ? (
              <Badge tone="accent">{actionLogCopy.edited}</Badge>
            ) : null}
          </div>
          <p className="line-clamp-2 text-body text-text-primary">{action.description}</p>
          <p className="flex flex-wrap gap-x-2 font-mono text-caption text-text-secondary">
            <span>{action.timeLabel}</span>
            <span aria-hidden="true">·</span>
            <span>{action.serviceLabel}</span>
            <span aria-hidden="true">·</span>
            <span>{action.costLabel}</span>
          </p>
        </div>
        <Icon
          name="chevron-left"
          size="sm"
          className="mt-2 rotate-180 text-text-secondary"
        />
      </Link>
    </li>
  );
}

/**
 * Screen 15, Action Log. The status of the most recent action owns the first view; the filters and
 * the rest of the list stay quieter beneath it (Screen 15 → Visual Focus). Every filter is a link
 * that carries its state in the URL, and the two forms submit the filters they do not edit as
 * hidden inputs, so a filtered log is shareable, survives a reload, and the back button works.
 */
export function ActionLogView({
  latest,
  rows,
  statusFilter,
  category,
  sort,
  range,
  q,
  locale,
  cursor,
  nextCursor,
  loadError,
  empty,
  noMatch,
}: ActionLogViewProps) {
  const total = rows.length + (latest === null ? 0 : 1);
  const applied: AppliedFilters = { status: statusFilter, category, sort, range, q };
  const customApplied: AppliedFilters = {
    ...applied,
    range: { preset: "custom", from: null, to: null },
  };
  const customDates = range.preset === "custom" ? range : null;
  const customTarget: ActivityRange = customDates ?? { preset: "custom", from: null, to: null };
  const rangeLabel = rangeDescription(range, locale);

  return (
    <div className="flex flex-col gap-8">
      <ActivityHeader
        backHref="/home"
        backLabel={actionLogCopy.back}
        title={actionLogCopy.title}
        intro={actionLogCopy.intro}
      />

      <form method="get" action="/activity" className="flex flex-wrap items-end gap-3">
        <FilterHiddenInputs filters={applied} includeQuery={false} />
        <label htmlFor="activity-search" className="flex min-w-64 flex-1 flex-col gap-2">
          <span className="text-label text-text-secondary">{actionLogCopy.search.label}</span>
          <input
            id="activity-search"
            name="q"
            type="search"
            defaultValue={q}
            placeholder={actionLogCopy.search.placeholder}
            className={cx(
              "h-input-height w-full rounded-md border border-border bg-surface px-3 text-body text-text-primary placeholder:text-text-secondary focus:border-dusk-500",
              focusRing,
            )}
          />
        </label>
        <button type="submit" className={buttonClassName("secondary")}>
          {actionLogCopy.search.action}
        </button>
      </form>

      <OfflineNotice
        title={actionLogCopy.offline.title}
        body={actionLogCopy.offline.body}
      />

      {loadError ? (
        <Alert
          tone="error"
          title={actionLogCopy.errors.title}
          action={
            <RetryButton label={actionLogCopy.errors.retry} />
          }
        >
          {actionLogCopy.errors.body}
        </Alert>
      ) : empty ? (
        <EmptyState
          title={actionLogCopy.empty.title}
          body={actionLogCopy.empty.body}
          headingLevel={2}
          action={<ButtonLink href="/home">{actionLogCopy.empty.action}</ButtonLink>}
        />
      ) : (
        <>
          {latest === null ? null : <LatestAction action={latest} />}

          <section aria-labelledby="action-log-filters" className="flex flex-col gap-4">
            <h2 id="action-log-filters" className="sr-only">
              {actionLogCopy.filters.statusLabel}
            </h2>

            <div
              role="group"
              aria-label={actionLogCopy.filters.statusLabel}
              className="flex flex-wrap gap-2"
            >
              {(["all", "waiting", "executed", "failed", "undone"] as const).map(
                (candidate) => (
                  <FilterLink
                    key={candidate}
                    href={activityHref({ ...applied, status: candidate })}
                    active={statusFilter === candidate}
                  >
                    {actionLogCopy.filters.status[candidate]}
                  </FilterLink>
                ),
              )}
            </div>

            <div
              role="group"
              aria-label={actionLogCopy.filters.categoryLabel}
              className="flex flex-wrap gap-2"
            >
              <FilterLink
                href={activityHref({ ...applied, category: null })}
                active={category === null}
              >
                {actionLogCopy.filters.status.all}
              </FilterLink>
              {(["messaging", "scheduling", "purchase", "data_share"] as const).map(
                (candidate) => (
                  <FilterLink
                    key={candidate}
                    href={activityHref({ ...applied, category: candidate })}
                    active={category === candidate}
                  >
                    {actionLogCopy.categories[candidate]}
                  </FilterLink>
                ),
              )}
            </div>

            <div
              role="group"
              aria-label={actionLogCopy.filters.rangeLabel}
              className="flex flex-wrap gap-2"
            >
              <FilterLink
                href={activityHref({ ...applied, range: { preset: "all", from: null, to: null } })}
                active={range.preset === "all"}
              >
                {actionLogCopy.filters.range.all}
              </FilterLink>
              {ACTIVITY_RANGE_PRESETS.map((preset) => (
                <FilterLink
                  key={preset}
                  href={activityHref({ ...applied, range: { preset, from: null, to: null } })}
                  active={range.preset === preset}
                >
                  {actionLogCopy.filters.range[preset]}
                </FilterLink>
              ))}
              <FilterLink
                href={activityHref({ ...applied, range: customTarget })}
                active={range.preset === "custom"}
              >
                {actionLogCopy.filters.range.custom}
              </FilterLink>
            </div>

            <form
              method="get"
              action="/activity"
              aria-label={actionLogCopy.filters.customLabel}
              className="flex flex-wrap items-end gap-3"
            >
              <FilterHiddenInputs filters={customApplied} includeRangeDates={false} />
              <Field
                id="activity-date-from"
                label={actionLogCopy.filters.custom.from}
                className="min-w-36 flex-1 tablet:w-44 tablet:flex-none"
              >
                {({ id }) => (
                  <Input
                    id={id}
                    type="date"
                    name="from"
                    defaultValue={customDates?.from ?? ""}
                    max={customDates?.to ?? undefined}
                  />
                )}
              </Field>
              <Field
                id="activity-date-to"
                label={actionLogCopy.filters.custom.to}
                className="min-w-36 flex-1 tablet:w-44 tablet:flex-none"
              >
                {({ id }) => (
                  <Input
                    id={id}
                    type="date"
                    name="to"
                    defaultValue={customDates?.to ?? ""}
                    min={customDates?.from ?? undefined}
                  />
                )}
              </Field>
              <button type="submit" className={buttonClassName("ghost")}>
                {actionLogCopy.filters.custom.apply}
              </button>
            </form>

            <div
              role="group"
              aria-label={actionLogCopy.filters.sortLabel}
              className="flex flex-wrap items-center gap-2"
            >
              <FilterLink
                href={activityHref({ ...applied, sort: "newest" })}
                active={sort === "newest"}
              >
                {actionLogCopy.filters.sort.newest}
              </FilterLink>
              <FilterLink
                href={activityHref({ ...applied, sort: "oldest" })}
                active={sort === "oldest"}
              >
                {actionLogCopy.filters.sort.oldest}
              </FilterLink>
            </div>
          </section>

          <section aria-labelledby="action-log-list" className="flex flex-col gap-3">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 id="action-log-list" className="font-display text-heading-2 text-text-primary">
                {actionLogCopy.listHeading}
              </h2>
              <p className="font-mono text-caption text-text-secondary">
                {actionLogCopy.rows.count(total)}
              </p>
            </div>

            {noMatch ? (
              <EmptyState
                title={actionLogCopy.noMatch.title}
                body={actionLogCopy.noMatch.body(rangeLabel)}
                headingLevel={2}
                action={
                  <ButtonLink href={activityHref({})}>
                    {actionLogCopy.noMatch.action}
                  </ButtonLink>
                }
              />
            ) : (
              <ul className="flex flex-col">
                {rows.map((row) => (
                  <ActionRow key={row.id} action={row} />
                ))}
              </ul>
            )}

            <div className="flex flex-wrap items-center gap-3 pt-2">
              {cursor === null ? null : (
                <ButtonLink
                  variant="ghost"
                  href={activityHref({ ...applied })}
                >
                  {actionLogCopy.rows.backToNewest}
                </ButtonLink>
              )}
              {nextCursor === null ? null : (
                <ButtonLink
                  variant="outline"
                  href={activityHref({ ...applied, cursor: nextCursor })}
                >
                  {actionLogCopy.rows.nextPage}
                </ButtonLink>
              )}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
