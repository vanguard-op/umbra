import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { Alert } from "@/components/primitives/alert";
import { ButtonLink } from "@/components/primitives/button";
import { getMessages } from "@/lib/messages";
import { getSessionApi } from "@/lib/api/server";

import { deleteAccountAction, signOutAction, updateProfileAction } from "./account-actions";
import { settingsCopy } from "./copy";
import { DevicesSection } from "./devices-section";
import { saveNotificationAction } from "./notification-actions";
import { removePasskeyAction } from "./passkey-actions";
import { ScreenHeader } from "./screen-header";
import { SettingsView } from "./settings-view";
import { DevicesSkeleton } from "./skeletons";

const messages = getMessages(undefined);

export const metadata: Metadata = {
  title: `Settings · ${messages.shell.productName}`,
  description: settingsCopy.intro,
};

/**
 * Screen 18: the owner profile, notification choice, and the quiet paths to policy and shadow
 * memory. The passkey list streams behind its own skeleton so a slow device read never delays the
 * profile.
 *
 * The profile and preference are personal reads, so the route stays dynamic and never caches. A
 * preference that has not been created yet reads as `not_found` and renders the defaults; any other
 * failure is shown inline beside the notification block while the profile remains usable.
 */
export default async function SettingsPage() {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome");

  const [userResult, preferenceResult] = await Promise.all([
    session.client.call("getCurrentUser"),
    session.client.call("getNotificationPreference"),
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

  return (
    <SettingsView
      user={userResult.data}
      notification={notification}
      notificationFailed={notificationFailed}
      onSaveProfile={updateProfileAction}
      onSaveNotification={saveNotificationAction}
      onSignOut={signOutAction}
      onDeleteAccount={deleteAccountAction}
      devices={
        <Suspense fallback={<DevicesSkeleton />}>
          <DevicesLoader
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
