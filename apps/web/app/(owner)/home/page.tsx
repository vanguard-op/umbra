import type { Metadata } from "next";
import { redirect } from "next/navigation";

import {
  formatDigestBuiltAt,
  formatQuietEnd,
  type DigestRecord,
} from "../../../lib/digest";
import { getSessionApi } from "../../../lib/api/server";
import type { components } from "../../../lib/api/schema";

import { homeCopy } from "./copy";
import {
  activeThreads,
  approvalCategoryLabel,
  approvalRiskLabel,
  formatCost,
  formatDigestHour,
  formatRelative,
  ownerShadowThread,
  pendingApprovals,
  proposedMemories,
  shadowCardFor,
  threadRowFor,
} from "./format";
import { openOwnerShadowThread } from "./shadow-thread-actions";
import {
  HomeView,
  type HomeDecisionView,
  type HomeDigestView,
} from "./home-view";

export const metadata: Metadata = {
  title: homeCopy.title,
};

type ApprovalListItem = components["schemas"]["ApprovalListItem"];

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
 * Home's digest card state (Screen 6 → Digest card, FEAT-012). A digest that exists opens on
 * Screen 27; when none has been built the card names when the next one is due and opens the
 * notification settings instead.
 */
function digestCardFor(input: {
  readonly digest: DigestRecord | undefined;
  readonly digestHour: number | null;
  readonly enabled: boolean;
  readonly quietEnd: string | undefined;
  readonly locale: string;
  readonly timeZone: string;
}): HomeDigestView {
  const { digest } = input;
  const nextHourLabel =
    input.digestHour === null ? null : formatDigestHour(input.digestHour, input.locale);

  if (digest === undefined) {
    return { kind: "empty", nextHourLabel, enabled: input.enabled };
  }
  if (digest.state === "failed") {
    return { kind: "failed" };
  }
  const builtLabel = formatDigestBuiltAt(digest, input.locale, input.timeZone);
  if (digest.state === "held") {
    return {
      kind: "held",
      counts: digest.counts,
      resumeLabel: formatQuietEnd(input.quietEnd, input.locale),
    };
  }
  return { kind: "newest", counts: digest.counts, builtLabel };
}

/**
 * Screen 6, Home. Reads the owner, the recent threads, the decidable approvals, the digest, and
 * the shadow in parallel so one slow section never blocks the others (Screen 6 → States,
 * FEAT-012).
 */
export default async function HomePage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const now = new Date();
  const [user, threads, approvals, preference, shadow, memories, digests] =
    await Promise.all([
      api.client.call("getCurrentUser"),
      api.client.call("listThreads", { query: { limit: 100 } }),
      api.client.call("listApprovals", { query: { status: "pending", limit: 100 } }),
      api.client.call("getNotificationPreference"),
      api.client.call("getCurrentShadow"),
      api.client.call("listShadowMemories", {
        query: { status: "proposed", limit: 100 },
      }),
      api.client.call("listDigests", { query: { limit: 1 } }),
    ]);

  const locale = user.ok ? user.data.locale : "en-US";
  const timeZone = user.ok ? user.data.timeZone : "Etc/UTC";
  const displayName = user.ok ? user.data.displayName : undefined;
  const viewerId = user.ok ? user.data.id : undefined;

  const rows = threads.ok
    ? activeThreads(threads.data.items, now)
        .slice(0, 5)
        .map((item) => threadRowFor(item, now, locale, viewerId))
    : [];
  const waiting = approvals.ok ? pendingApprovals(approvals.data.items, now) : [];
  const decision = waiting[0] === undefined ? null : decisionFor(waiting[0], waiting.length, now, locale);

  const digest = digestCardFor({
    digest: digests.ok ? digests.data.items[0] : undefined,
    digestHour: preference.ok ? preference.data.digestHour : null,
    enabled: preference.ok ? preference.data.channels !== "none" : true,
    quietEnd: preference.ok ? preference.data.quietEnd : undefined,
    locale,
    timeZone,
  });

  const digestError = !digests.ok;

  const proposals = memories.ok ? proposedMemories(memories.data.items) : [];
  const shadowCard = shadowCardFor({
    shadowName: shadow.ok ? shadow.data.name : homeCopy.shadow.fallbackName,
    thread: threads.ok ? ownerShadowThread(threads.data.items) : undefined,
    proposals,
  });

  return (
    <HomeView
      displayName={displayName}
      decision={decision}
      decisionError={!approvals.ok}
      threads={rows}
      threadsError={!threads.ok}
      digest={digest}
      digestError={digestError}
      shadow={shadowCard}
      shadowError={!shadow.ok || !threads.ok}
      onStartShadow={openOwnerShadowThread}
      empty={
        approvals.ok &&
        threads.ok &&
        waiting.length === 0 &&
        rows.length === 0 &&
        proposals.length === 0
      }
    />
  );
}
