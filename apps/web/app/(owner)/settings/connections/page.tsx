import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert } from "@/components/primitives/alert";
import { ButtonLink } from "@/components/primitives/button";
import { getSessionApi } from "@/lib/api/server";

import { connectionsCopy } from "../copy";
import { ScreenHeader } from "../screen-header";
import { ConnectionsView } from "./connections-view";
import {
  revokeConnectionAction,
  startConnectionAction,
} from "./connection-actions";
import { providerCardsFor } from "./format";

export const metadata: Metadata = {
  title: connectionsCopy.title,
  description: connectionsCopy.intro,
};

/**
 * Screen 14, Connections. The grants are one personal read; the owner profile supplies the locale
 * and zone for the connected time. A failed read renders an inline retry while the shell stays.
 */
export default async function ConnectionsPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [user, connections] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listConnections", { query: { limit: 100 } }),
  ]);

  if (!connections.ok) {
    if (connections.failure.code === "unauthenticated") redirect("/welcome");
    return (
      <div className="flex flex-col gap-8">
        <ScreenHeader
          backHref="/settings"
          backLabel={connectionsCopy.back}
          title={connectionsCopy.title}
          intro={connectionsCopy.intro}
        />
        <Alert
          tone="error"
          title={connectionsCopy.errors.loadTitle}
          action={
            <ButtonLink href="/settings/connections" variant="outline">
              {connectionsCopy.errors.retry}
            </ButtonLink>
          }
        >
          {connectionsCopy.errors.loadBody}
        </Alert>
      </div>
    );
  }

  const locale = user.ok ? user.data.locale : "en-US";
  const timeZone = user.ok ? user.data.timeZone : "Etc/UTC";

  return (
    <ConnectionsView
      cards={providerCardsFor(connections.data.items, locale, timeZone)}
      connectionsCount={connections.data.items.length}
      onStart={startConnectionAction}
      onRevoke={revokeConnectionAction}
    />
  );
}
