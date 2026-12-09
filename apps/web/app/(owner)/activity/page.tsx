import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert } from "@/components/primitives/alert";
import { ButtonLink } from "@/components/primitives/button";
import { getSessionApi } from "@/lib/api/server";

import { ActivityHeader } from "./activity-header";
import { ActionLogView } from "./action-log-view";
import { actionLogCopy } from "./copy";
import {
  actionListQuery,
  actionRowFor,
  activityHref,
  isRangeApplied,
  parseCategory,
  parseRange,
  parseSort,
  parseStatusFilter,
  sortActions,
  type SortOrder,
} from "./format";

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

export const metadata: Metadata = {
  title: actionLogCopy.title,
  description: actionLogCopy.intro,
};

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 15, Action Log. Filters, the date range, sort, and the cursor are URL parameters so a
 * filtered log is shareable and the back button restores the previous view (FEAT-008). The owner
 * profile is read first: the range presets count calendar days in the owner's zone, so the list
 * cannot be requested until that zone is known.
 */
export default async function ActivityPage({
  searchParams,
}: Readonly<{ searchParams: SearchParams }>) {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const params = await searchParams;
  const statusFilter = parseStatusFilter(firstValue(params.status));
  const category = parseCategory(firstValue(params.category));
  const sort: SortOrder = parseSort(firstValue(params.sort));
  const range = parseRange(
    firstValue(params.range),
    firstValue(params.from),
    firstValue(params.to),
  );
  const q = firstValue(params.q)?.trim() ?? "";
  const cursorValue = firstValue(params.cursor);
  const cursor =
    cursorValue !== undefined && cursorValue.trim().length > 0 ? cursorValue.trim() : null;

  const user = await api.client.call("getCurrentUser");
  const locale = user.ok ? user.data.locale : "en-US";
  const timeZone = user.ok ? user.data.timeZone : "Etc/UTC";

  const query = actionListQuery(
    { statusFilter, category, range },
    { now: new Date(), timeZone, cursor },
  );

  const actions = await api.client.call("listActions", { query });

  if (!actions.ok) {
    if (actions.failure.code === "unauthenticated") redirect("/welcome");
    return (
      <div className="flex flex-col gap-8">
        <ActivityHeader
          backHref="/home"
          backLabel={actionLogCopy.back}
          title={actionLogCopy.title}
          intro={actionLogCopy.intro}
        />
        <Alert
          tone="error"
          title={actionLogCopy.errors.title}
          action={
            <ButtonLink
              href={activityHref({ status: statusFilter, category, sort, range, q })}
              variant="outline"
            >
              {actionLogCopy.errors.retry}
            </ButtonLink>
          }
        >
          {actionLogCopy.errors.body}
        </Alert>
      </div>
    );
  }

  const ordered = sortActions(actions.data.items, sort);
  const allRows = ordered.map((action) => actionRowFor(action, locale, timeZone));
  const needle = q.toLocaleLowerCase(locale);
  const rows =
    needle.length === 0
      ? allRows
      : allRows.filter((row) =>
          `${row.description} ${row.categoryLabel} ${row.statusLabel} ${row.serviceLabel}`
            .toLocaleLowerCase(locale)
            .includes(needle),
        );
  const latest = rows[0] ?? null;
  const rest = rows.slice(1);
  // A custom range with no dates yet is unbounded, so it filters nothing.
  const filtered =
    statusFilter !== "all" ||
    category !== null ||
    isRangeApplied(range) ||
    cursor !== null ||
    q.length > 0;

  return (
    <ActionLogView
      latest={latest}
      rows={rest}
      statusFilter={statusFilter}
      category={category}
      sort={sort}
      range={range}
      q={q}
      locale={locale}
      cursor={cursor}
      nextCursor={actions.data.nextCursor}
      loadError={false}
      empty={rows.length === 0 && !filtered}
      noMatch={rows.length === 0 && filtered}
    />
  );
}
