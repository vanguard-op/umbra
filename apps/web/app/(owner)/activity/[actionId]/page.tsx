import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert, ButtonLink } from "../../../../components/primitives";
import { getSessionApi } from "../../../../lib/api/server";

import { ActivityHeader } from "../activity-header";
import { actionDetailCopy } from "../copy";
import { ActionDetailView } from "./action-detail-view";
import { continueAuthentication, undoAction } from "./actions";
import { RetryButton } from "../../home/notices";

export const metadata: Metadata = {
  title: actionDetailCopy.title,
  description: actionDetailCopy.summary.heading,
};

interface ActionDetailPageProps {
  readonly params: Promise<{ actionId: string }>;
}

function Unavailable() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8">
      <ActivityHeader
        backHref="/activity"
        backLabel={actionDetailCopy.back}
        title={actionDetailCopy.title}
      />
      <div className="flex flex-col gap-3">
        <h2 className="text-heading-1 text-text-primary">
          {actionDetailCopy.errors.notFoundTitle}
        </h2>
        <p className="text-body text-text-secondary">
          {actionDetailCopy.errors.notFoundBody}
        </p>
        <div>
          <ButtonLink variant="outline" href="/activity">
            {actionDetailCopy.errors.back}
          </ButtonLink>
        </div>
      </div>
    </div>
  );
}

/**
 * Screen 16, Action Detail. The action, its approval history, and the owner profile are read
 * together so the result, the undo control, and the supporting policy card paint from one
 * snapshot. A missing or forbidden action reads as unavailable; any other failure retries in place.
 */
export default async function ActionDetailPage({ params }: ActionDetailPageProps) {
  const { actionId } = await params;
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [user, action, approvals] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("getAction", { path: { actionId } }),
    api.client.call("listApprovals", { query: { actionId, limit: 100 } }),
  ]);

  if (!action.ok) {
    if (action.failure.code === "unauthenticated") redirect("/welcome");
    if (action.failure.code === "not_found" || action.failure.code === "forbidden") {
      return <Unavailable />;
    }
    return (
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-8">
        <ActivityHeader
          backHref="/activity"
          backLabel={actionDetailCopy.back}
          title={actionDetailCopy.title}
        />
        <Alert
          tone="error"
          title={actionDetailCopy.errors.title}
          action={<RetryButton label={actionDetailCopy.errors.retry} />}
        >
          {actionDetailCopy.errors.body}
        </Alert>
        <div>
          <ButtonLink variant="outline" href="/activity">
            {actionDetailCopy.errors.back}
          </ButtonLink>
        </div>
      </div>
    );
  }

  const approvalHistory = approvals.ok
    ? approvals.data.items
        .map((item) => item.approval)
        .filter((approval) => approval.actionId === action.data.id)
    : [];

  return (
    <ActionDetailView
      action={action.data}
      approvals={approvalHistory}
      approvalsError={!approvals.ok}
      locale={user.ok ? user.data.locale : "en-US"}
      timeZone={user.ok ? user.data.timeZone : "Etc/UTC"}
      onUndo={undoAction}
      onAuthenticate={continueAuthentication}
    />
  );
}
