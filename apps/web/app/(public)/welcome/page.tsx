import type { Metadata } from "next";

import { Alert, ButtonLink } from "@/components/primitives";
import { BrandMark } from "@/components/shell";
import { sanitizeReturnPath } from "@/lib/auth/return-path";

import { getOnboardingCopy } from "../onboarding-copy";
import { WelcomeOnlineNotice } from "./online-notice";

export const metadata: Metadata = {
  title: "Welcome",
};

interface WelcomePageProps {
  readonly searchParams: Promise<{
    readonly next?: string | string[];
    readonly under_age?: string | string[];
  }>;
}

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 1: Welcome (FEAT-001, Flow 1).
 *
 * The mark and the one-line promise own the first view at every device class. The two entry
 * actions sit beside the promise on a wide screen and beneath it on a narrow one, with the privacy
 * note kept quieter than either action. The route is signed-out only; middleware sends a session
 * holder on to their destination.
 */
export default async function WelcomePage({ searchParams }: WelcomePageProps) {
  const params = await searchParams;
  const rawNext = first(params.next);
  const nextPath = sanitizeReturnPath(rawNext);
  const linkError = rawNext !== undefined && rawNext.trim().length > 0 && nextPath === null;
  const underAge = first(params.under_age) === "1";
  const copy = getOnboardingCopy();

  const nextQuery =
    nextPath === null ? "" : `?next=${encodeURIComponent(nextPath)}`;
  const createAccountHref = `/age${nextQuery}`;
  const signInHref = `/sign-up?mode=sign-in${
    nextPath === null ? "" : `&next=${encodeURIComponent(nextPath)}`
  }`;

  return (
    <section className="flex flex-1 flex-col justify-center py-8 tablet:py-7 desktop:py-8">
      <div className="grid gap-8 desktop:grid-cols-2 desktop:items-end desktop:gap-7">
        <div className="flex flex-col gap-6">
          <span className="flex size-8 items-center justify-center">
            <BrandMark className="scale-200 text-dusk-700" />
          </span>

          <div className="flex flex-col gap-4">
            <h1 className="max-w-2xl text-display-1 text-text-primary">
              {copy.welcome.headline}
            </h1>
            <p className="max-w-xl text-body-lg text-text-secondary">{copy.welcome.lede}</p>
          </div>
        </div>

        <div className="flex w-full max-w-sm flex-col gap-5 justify-self-start desktop:justify-self-end">
          {linkError ? (
            <Alert
              tone="error"
              title={copy.welcome.linkErrorTitle}
              action={
                <ButtonLink href="/welcome" variant="outline">
                  {copy.welcome.linkErrorAction}
                </ButtonLink>
              }
            >
              {copy.welcome.linkErrorBody}
            </Alert>
          ) : null}

          {underAge ? (
            <Alert tone="warning" title={copy.welcome.ageFloorTitle}>
              {copy.welcome.ageFloorBody}
            </Alert>
          ) : null}

          <WelcomeOnlineNotice />

          <div
            role="group"
            aria-label={copy.welcome.actionsLabel}
            className="flex flex-col gap-3"
          >
            <ButtonLink href={createAccountHref} className="w-full">
              {copy.welcome.createAccount}
            </ButtonLink>
            <ButtonLink href={signInHref} variant="outline" className="w-full">
              {copy.welcome.signIn}
            </ButtonLink>
          </div>

          {nextPath === null ? null : (
            <p className="text-caption text-text-secondary">{copy.welcome.nextHint}</p>
          )}

          <p className="border-t border-border pt-5 text-caption text-text-secondary">
            {copy.welcome.privacyNote}
          </p>
        </div>
      </div>
    </section>
  );
}
