import type { Metadata } from "next";
import { redirect } from "next/navigation";

import {
  digestGroups,
  digestItemCount,
  formatQuietEnd,
  isDigestEmptyDay,
  type DigestItemRecord,
  type DigestRecord,
} from "../../../lib/digest";
import { getSessionApi } from "../../../lib/api/server";
import type { C001Client } from "../../../lib/api/client";

import { retryDigestAction } from "./actions";
import { digestCopy } from "./copy";
import { DigestView } from "./digest-view";
import {
  categoryLabel,
  digestHeaderLabels,
  digestRowFor,
  earlierDigestFor,
  type DigestEarlierView,
  type DigestGroupView,
  type DigestTarget,
} from "./format";
import { formatDigestHour } from "../home/format";

export const metadata: Metadata = {
  title: digestCopy.title,
  description: digestCopy.intro,
};

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function targetKey(item: DigestItemRecord): string {
  return `${item.targetType}:${item.targetId}`;
}

/**
 * Reads the live thread or action behind every item of the selected digest. A digest item names
 * only its target, so the participant, text, and result come from these reads and never from
 * duplicated digest copy (C-001, FEAT-012, Screen 27).
 */
async function readTargets(
  api: C001Client,
  items: readonly DigestItemRecord[],
): Promise<ReadonlyMap<string, DigestTarget>> {
  const threadIds = [
    ...new Set(
      items
        .filter((item) => item.targetType === "thread")
        .map((item) => item.targetId),
    ),
  ];
  const actionIds = [
    ...new Set(
      items
        .filter((item) => item.targetType === "action")
        .map((item) => item.targetId),
    ),
  ];

  const [threads, actions] = await Promise.all([
    Promise.all(
      threadIds.map(async (threadId) => ({
        threadId,
        result: await api.call("getThread", { path: { threadId } }),
      })),
    ),
    Promise.all(
      actionIds.map(async (actionId) => ({
        actionId,
        result: await api.call("getAction", { path: { actionId } }),
      })),
    ),
  ]);

  const targets = new Map<string, DigestTarget>();
  for (const { threadId, result } of threads) {
    targets.set(
      `thread:${threadId}`,
      result.ok ? { kind: "thread", detail: result.data } : { kind: "unavailable" },
    );
  }
  for (const { actionId, result } of actions) {
    targets.set(
      `action:${actionId}`,
      result.ok ? { kind: "action", action: result.data } : { kind: "unavailable" },
    );
  }
  return targets;
}

function earlierDigests(
  digests: readonly DigestRecord[],
  selected: DigestRecord,
  locale: string,
  timeZone: string,
  selectedId: string,
): DigestEarlierView[] {
  return digests
    .filter((digest) => digest.id !== selectedId && digest.periodEnd < selected.periodEnd)
    .map((digest) => earlierDigestFor(digest, locale, timeZone, selectedId));
}

/**
 * Screen 27, Digest (FEAT-012, Flow 11). Reads the owner's digests, the notification preference
 * for the quiet-window end, and the live target of every item in the selected digest. A requested
 * `digest` that is not in the page falls back to the latest digest rather than an empty screen.
 */
export default async function DigestPage({ searchParams }: { readonly searchParams: SearchParams }) {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const params = await searchParams;
  const requestedId = firstValue(params.digest);

  const [user, preference, digests] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("getNotificationPreference"),
    api.client.call("listDigests", { query: { limit: 100 } }),
  ]);

  if (!user.ok && user.failure.code === "unauthenticated") redirect("/welcome");
  if (!user.ok || !digests.ok) {
    if (!digests.ok && digests.failure.code === "unauthenticated") redirect("/welcome");
    return (
      <DigestView
        status="error"
        period={null}
        built={null}
        groups={[]}
        totalItems={0}
        held={false}
        heldResumeLabel={null}
        emptyDay={false}
        earlier={[]}
        olderSelected={false}
        empty={null}
        digestHour={null}
        onRetry={retryDigestAction}
      />
    );
  }

  const locale = user.data.locale;
  const timeZone = user.data.timeZone;
  const digestHour = preference.ok ? preference.data.digestHour : null;
  const nextHourLabel =
    digestHour === null ? null : formatDigestHour(digestHour, locale);
  const enabled = preference.ok ? preference.data.channels !== "none" : true;
  const all = digests.data.items;

  if (all.length === 0) {
    return (
      <DigestView
        status="empty"
        period={null}
        built={null}
        groups={[]}
        totalItems={0}
        held={false}
        heldResumeLabel={null}
        emptyDay={false}
        earlier={[]}
        olderSelected={false}
        empty={{ nextHourLabel, enabled }}
        digestHour={digestHour}
        onRetry={retryDigestAction}
      />
    );
  }

  const latest = all[0];
  const selected = all.find((digest) => digest.id === requestedId) ?? latest;
  const olderSelected = selected.id !== latest.id;
  const failed = selected.state === "failed";
  const now = new Date();
  // A failed build has no items, so there is nothing live to read for it.
  const targets = failed
    ? new Map<string, DigestTarget>()
    : await readTargets(api.client, selected.items);

  const groups: DigestGroupView[] = digestGroups(selected).map((group) => ({
    category: group.category,
    label: categoryLabel(group.category),
    count: group.count,
    rows: group.items.map((item) =>
      digestRowFor(item, targets.get(targetKey(item)) ?? { kind: "unavailable" }, {
        viewerId: user.data.id,
        now,
        locale,
      }),
    ),
  }));

  const held = selected.state === "held";
  const heldResumeLabel =
    held && preference.ok
      ? formatQuietEnd(preference.data.quietEnd, locale)
      : null;
  const emptyDay =
    !olderSelected &&
    !failed &&
    !held &&
    enabled &&
    digestHour !== null &&
    isDigestEmptyDay(latest, now, timeZone, digestHour);

  const header = digestHeaderLabels(selected, locale, timeZone);

  return (
    <DigestView
      status={failed ? "failed" : "ready"}
      period={header.period.length === 0 ? null : header.period}
      built={header.built}
      groups={failed ? [] : groups}
      totalItems={failed ? 0 : digestItemCount(selected)}
      held={held}
      heldResumeLabel={heldResumeLabel}
      emptyDay={emptyDay}
      earlier={earlierDigests(all, selected, locale, timeZone, selected.id)}
      olderSelected={olderSelected}
      empty={null}
      digestHour={digestHour}
      onRetry={retryDigestAction}
    />
  );
}
