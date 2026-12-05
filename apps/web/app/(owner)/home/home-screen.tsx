import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";

import { HomeView } from "./home-view";

/**
 * Loads Screen 6 through C-001. Approvals and threads are independent reads so a failed section can
 * retry inline while the other stays usable (Screen 6 → States). The digest is FEAT-012.
 */
export async function HomeScreen() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [user, approvals, threads] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listApprovals", { query: { status: "pending", limit: 100 } }),
    api.client.call("listThreads", { query: { limit: 100 } }),
  ]);

  return (
    <HomeView
      displayName={user.ok ? user.data.displayName : undefined}
      locale={user.ok ? user.data.locale : undefined}
      approvals={approvals.ok ? approvals.data.items : []}
      threads={threads.ok ? threads.data.items : []}
      approvalsError={!approvals.ok}
      threadsError={!threads.ok}
      now={new Date()}
    />
  );
}
