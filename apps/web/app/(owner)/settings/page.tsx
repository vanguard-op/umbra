import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { Alert } from "@/components/primitives/alert";
import { ButtonLink } from "@/components/primitives/button";
import { getMessages } from "@/lib/messages";
import { getSessionApi } from "@/lib/api/server";

import { signOutAction, updateProfileAction } from "./account-actions";
import { settingsCopy } from "./copy";
import { DevicesSection } from "./devices-section";
import { saveNotificationAction } from "./notification-actions";
import { removePasskeyAction } from "./passkey-actions";
import { ReportsSection } from "./reports-section";
import { ScreenHeader } from "./screen-header";
import { SettingsView } from "./settings-view";
import { DevicesSkeleton, ReportsSkeleton } from "./skeletons";
import { previewVoiceAction, saveVoiceAction } from "./voice-actions";

const messages = getMessages(undefined);

export const metadata: Metadata = {
  title: `Settings · ${messages.shell.productName}`,
  description: settingsCopy.intro,
};

/**
 * Screen 18: the owner profile, notification choice, the shadow voice, and the quiet paths to
 * policy and shadow memory. The passkey list streams behind its own skeleton so a slow device read
 * never delays the profile.
 *
 * The profile and preference are personal reads, so the route stays dynamic and never caches. A
 * preference that has not been created yet reads as `not_found` and renders the defaults; any other
 * failure is shown inline beside the notification block while the profile remains usable.
 */
export default async function SettingsPage() {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome");

  const [userResult, preferenceResult, shadowResult] = await Promise.all([
    session.client.call("getCurrentUser"),
    session.client.call("getNotificationPreference"),
    session.client.call("getCurrentShadow"),
  ]);

  if (!userResult.ok) {
    if (userResult.failure.code === "unauthenticated") redirect("/welcome");
    return (
      <div className="flex flex-col gap-8">
        <ScreenHeader
          backHref="/home"
          backLabel={settingsCopy.back}
          title={settingsCopy.title}
          intro={settingsCopy.intro}
        />
        <Alert
          tone="error"
          title={settingsCopy.loadError.title}
          action={
            <ButtonLink href="/settings" variant="outline">
              {settingsCopy.loadError.retry}
            </ButtonLink>
          }
        >
          {settingsCopy.loadError.body}
        </Alert>
      </div>
    );
  }

  const notification = preferenceResult.ok ? preferenceResult.data : null;
  const notificationFailed =
    !preferenceResult.ok && preferenceResult.failure.code !== "not_found";
  // A failed voice read keeps the profile and notification choice usable and shows the section's
  // own retry (Screen 18 -> Screen Error).
  const shadow = shadowResult.ok ? shadowResult.data : null;

  return (
    <SettingsView
      user={userResult.data}
      notification={notification}
      notificationFailed={notificationFailed}
      shadow={shadow}
      shadowFailed={!shadowResult.ok}
      onSaveProfile={updateProfileAction}
      onSaveNotification={saveNotificationAction}
      onSaveVoice={saveVoiceAction}
      onPreviewVoice={previewVoiceAction}
      onSignOut={signOutAction}
      devices={
        <Suspense fallback={<DevicesSkeleton />}>
          <DevicesLoader
            locale={userResult.data.locale}
            timeZone={userResult.data.timeZone}
          />
        </Suspense>
      }
      reports={
        <Suspense fallback={<ReportsSkeleton />}>
          <ReportsLoader
            locale={userResult.data.locale}
            timeZone={userResult.data.timeZone}
          />
        </Suspense>
      }
    />
  );
}

interface DevicesLoaderProps {
  readonly locale: string;
  readonly timeZone: string;
}

/**
 * The Device section's server read. It sits inside the page's Suspense boundary so the profile and
 * notification blocks paint first; a failure renders the section's own retry instead of failing the
 * whole screen.
 */
async function DevicesLoader({ locale, timeZone }: DevicesLoaderProps) {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome");

  const result = await session.client.call("listPasskeys", {
    query: { limit: 100 },
  });
  if (!result.ok && result.failure.code === "unauthenticated") {
    redirect("/welcome");
  }

  return (
    <DevicesSection
      devices={result.ok ? result.data.items : []}
      locale={locale}
      timeZone={timeZone}
      loadFailed={!result.ok}
      onRemove={removePasskeyAction}
    />
  );
}

interface ReportsLoaderProps {
  readonly locale: string;
  readonly timeZone: string;
}

/**
 * The Reports section's server read. It streams behind the page so the profile and notification
 * choice paint first; a failed read renders the section's own retry instead of failing the screen.
 * Thread names come from the conversation list so a row names the conversation without exposing
 * any other participant data.
 */
async function ReportsLoader({ locale, timeZone }: ReportsLoaderProps) {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome");

  const [reportsResult, threadsResult] = await Promise.all([
    session.client.call("listReports", { query: { limit: 100 } }),
    session.client.call("listThreads", { query: { limit: 100 } }),
  ]);
  if (!reportsResult.ok && reportsResult.failure.code === "unauthenticated") {
    redirect("/welcome");
  }

  const threadNames: Record<string, string> = {};
  if (threadsResult.ok) {
    for (const item of threadsResult.data.items) {
      if (item.counterpart !== undefined) {
        threadNames[item.thread.id] = item.counterpart.displayName;
      }
    }
  }

  const reports = reportsResult.ok
    ? [...reportsResult.data.items].sort(
        (first, second) => Date.parse(second.createdAt) - Date.parse(first.createdAt),
      )
    : [];

  return (
    <ReportsSection
      reports={reports}
      threadNames={threadNames}
      locale={locale}
      timeZone={timeZone}
      loadFailed={!reportsResult.ok}
    />
  );
}
