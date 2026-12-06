import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";
import type { components } from "../../../lib/api/schema";

import { homeCopy } from "./copy";
import {
  approvalCategoryLabel,
  approvalRiskLabel,
  executedToday,
  formatCost,
  formatDigestHour,
  formatRelative,
  pendingApprovals,
  recentThreads,
  resolvedToday,
  threadRowFor,
} from "./format";
import {
  HomeView,
  type HomeDecisionView,
  type HomeDigestItemView,
  type HomeDigestView,
} from "./home-view";

export const metadata: Metadata = {
  title: homeCopy.title,
};

type ApprovalListItem = components["schemas"]["ApprovalListItem"];
type ActionStatus = components["schemas"]["Action_properties-status"];

const EXECUTED: ActionStatus[] = ["executed"];

function decisionFor(
  item: ApprovalListItem,
  count: number,
  now: Date,
  locale: string,
): HomeDecisionView {
  const expires = formatRelative(item.approval.expiresAt, now, locale, "");
  return {
    threadId: item.action.threadId,
    description: item.action.description,
    categoryLabel: approvalCategoryLabel(item.action.category),
    costLabel: formatCost(item.action.costCents, locale),
    riskLabel: approvalRiskLabel(item.action.riskLevel),
    riskTone:
      item.action.riskLevel === "low"
        ? "success"
        : item.action.riskLevel === "medium"
          ? "warning"
          : "danger",
    expiresLabel:
      expires.length === 0 ? "" : homeCopy.decision.expires(expires),
    count,
  };
}

/**
 * Screen 6, Home. Reads the owner, the recent threads, the decidable approvals, today's completed
 * actions, and the digest schedule in parallel so one slow section never blocks the others
 * (Screen 6 → States, FEAT-012).
 */
export default async function HomePage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const now = new Date();
  const [user, threads, approvals, preference, actions] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listThreads", { query: { limit: 100 } }),
    api.client.call("listApprovals", { query: { status: "pending", limit: 100 } }),
    api.client.call("getNotificationPreference"),
    api.client.call("listActions", {
      query: { status: EXECUTED, limit: 100 },
    }),
  ]);

  const locale = user.ok ? user.data.locale : "en-US";
  const timeZone = user.ok ? user.data.timeZone : "Etc/UTC";
  const displayName = user.ok ? user.data.displayName : undefined;

  const rows = threads.ok
    ? recentThreads(threads.data.items, now)
        .slice(0, 5)
        .map((item) => threadRowFor(item, now, locale))
    : [];
  const waiting = approvals.ok ? pendingApprovals(approvals.data.items, now) : [];
  const decision = waiting[0] === undefined ? null : decisionFor(waiting[0], waiting.length, now, locale);

  const completed = actions.ok ? executedToday(actions.data.items, now, timeZone) : [];
  const resolved = threads.ok ? resolvedToday(threads.data.items, now, timeZone) : [];
  const firstWaitingThread = waiting[0]?.action.threadId;

  const completedItems: HomeDigestItemView[] = completed.map((action) => ({
    id: action.id,
    href: `/activity/${action.id}`,
    label: action.description,
    meta: `${approvalCategoryLabel(action.category)} · ${formatCost(action.costCents, locale)}`,
  }));

  const resolvedItems: HomeDigestItemView[] = resolved.map((item) => {
    const row = threadRowFor(item, now, locale);
    return {
      id: item.thread.id,
      href: row.href,
      label: row.name,
      meta: row.preview,
    };
  });

  const digest: HomeDigestView = {
    timeLabel: preference.ok ? formatDigestHour(preference.data.digestHour, locale) : null,
    digestHour: preference.ok ? preference.data.digestHour : null,
    actions: completedItems,
    threads: resolvedItems,
    waiting: {
      count: waiting.length,
      href:
        firstWaitingThread === undefined
          ? null
          : `/threads/${firstWaitingThread}`,
    },
    hasActivity:
      !actions.ok ||
      completedItems.length > 0 ||
      resolvedItems.length > 0 ||
      waiting.length > 0,
    moreHref: "/activity",
    actionsError: !actions.ok,
  };

  const digestError =
    !preference.ok && preference.failure.code !== "not_found";

  return (
    <HomeView
      displayName={displayName}
      decision={decision}
      decisionError={!approvals.ok}
      threads={rows}
      threadsError={!threads.ok}
      digest={digest}
      digestError={digestError}
      empty={approvals.ok && threads.ok && waiting.length === 0 && rows.length === 0}
    />
  );
}
