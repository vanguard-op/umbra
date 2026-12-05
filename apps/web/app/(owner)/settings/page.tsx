import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";

import { supportedTimeZones } from "./format";
import { SettingsView } from "./settings-view";

export const metadata: Metadata = {
  title: "Settings — Umbra",
};

/**
 * Screen 18, Phase 1 slice: profile, privacy, sign-out, and the Policy and Memory paths.
 *
 * The notification section arrives with FEAT-012 and the passkey device list with its own task, so
 * neither is composed here. The session gate and the display-name projection belong to the owner
 * layout and the middleware; this page owns only the settings read.
 */
export default async function SettingsPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const user = await api.client.call("getCurrentUser");
  const currentZone = user.ok ? (user.data.timeZone ?? "Etc/UTC") : "Etc/UTC";

  return (
    <SettingsView
      user={user.ok ? user.data : undefined}
      failed={!user.ok}
      timeZones={supportedTimeZones(currentZone)}
    />
  );
}
