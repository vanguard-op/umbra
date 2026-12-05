import { redirect } from "next/navigation";

import { Alert } from "../../../../components/primitives";
import { ActionLink } from "../../../(public)/action-link";
import { FlowHeader } from "../../../(public)/flow-header";
import { getOnboardingCopy } from "../../../(public)/onboarding-copy";
import { getSessionApi } from "../../../../lib/api/server";

import { ProfileForm } from "./profile-form";
import { DEFAULT_TIME_ZONE, timeZoneOptions } from "./time-zones";

/**
 * Screen 4: Profile Setup (`/onboarding/profile`), FEAT-001, EVT-004.
 *
 * The bearer session stays on the server. The existing photo is read through the authenticated
 * C-001 read path and passed to the form as a data URL so the browser never calls the gateway.
 */
export default async function ProfilePage() {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome?next=/onboarding/profile");

  const user = await session.client.call("getCurrentUser");
  const copy = getOnboardingCopy(user.ok ? user.data.locale : undefined);

  let photo: string | undefined;
  if (user.ok && user.data.photoUrl !== undefined) {
    const read = await session.client.call("getCurrentUserPhoto", { responseType: "blob" });
    if (read.ok) {
      const bytes = Buffer.from(await read.data.arrayBuffer());
      photo = `data:${read.data.type || "image/jpeg"};base64,${bytes.toString("base64")}`;
    }
  }

  return (
    <>
      <FlowHeader step={copy.profile.step} stepCount={copy.profile.stepCount} />
      <main
        id="flow-main"
        className="mx-auto w-full max-w-5xl px-4 pb-12 pt-8 tablet:px-6 tablet:pt-10"
      >
        {user.ok ? (
          <ProfileForm
            initialDisplayName={user.data.displayName}
            initialLocale={user.data.locale}
            initialTimeZone={user.data.timeZone ?? DEFAULT_TIME_ZONE}
            timeZones={timeZoneOptions(user.data.timeZone)}
            {...(photo === undefined ? {} : { initialPhoto: photo, showPhoto: true })}
            locale={user.data.locale}
          />
        ) : (
          <div className="mx-auto flex w-full max-w-xl flex-col gap-4">
            <h1 className="font-display text-display-2 text-text-primary">
              {copy.profile.title}
            </h1>
            <Alert
              tone="danger"
              title={copy.profile.loadErrorTitle}
              action={
                <ActionLink href="/onboarding/profile" variant="secondary">
                  {copy.common.retry}
                </ActionLink>
              }
            >
              {copy.profile.loadErrorBody}
            </Alert>
          </div>
        )}
      </main>
    </>
  );
}
