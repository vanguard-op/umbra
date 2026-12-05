import { Alert } from "../../../components/primitives";
import { sanitizeReturnPath } from "../../../lib/auth/return-path";

import { ActionLink } from "../action-link";
import { getOnboardingCopy } from "../onboarding-copy";

import { BrandMark } from "./brand-mark";
import { ConnectionNotice } from "./connection-notice";

interface WelcomePageProps {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 1: Welcome (`/welcome`).
 *
 * The mark and the one-line promise carry the first view; the two entry actions stay quieter. A
 * signed-out deep link arrives with a sanitised `next` target, which the sign-in entry preserves.
 * The screen itself is static, so the offline state is the only live region it needs.
 */
export default async function WelcomePage({ searchParams }: WelcomePageProps) {
  const copy = getOnboardingCopy();
  const params = await searchParams;
  const rawNext = firstValue(params.next);
  const next = sanitizeReturnPath(rawNext);
  const linkFailed = rawNext !== undefined && next === null;
  const ageFloor = firstValue(params.ageFloor) === "1";

  const signInHref =
    next === null
      ? "/sign-up?mode=sign-in"
      : `/sign-up?mode=sign-in&next=${encodeURIComponent(next)}`;

  return (
    <main id="flow-main" className="flex min-h-svh flex-col">
      <div className="mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center px-4 pb-10 pt-6 tablet:px-6 tablet:pt-10">
        <div className="mx-auto grid w-full max-w-5xl gap-8 tablet:max-w-2xl desktop:max-w-5xl desktop:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)] desktop:items-center desktop:gap-8">
          <section aria-labelledby="welcome-title" className="flex flex-col items-start">
            <div className="flex items-center gap-3 text-dusk-700">
              <BrandMark className="size-14" />
              <span className="font-display text-heading-1 text-text-primary">{copy.welcome.name}</span>
            </div>

            <h1
              id="welcome-title"
              className="mt-7 max-w-2xl text-balance font-display text-display-1 text-text-primary"
            >
              {copy.welcome.headline}
            </h1>
            <p className="mt-4 max-w-xl text-pretty text-body-lg text-text-secondary">
              {copy.welcome.lede}
            </p>
          </section>

          <section
            aria-labelledby="welcome-actions-title"
            className="flex flex-col gap-4 desktop:border-l desktop:border-border desktop:pl-8"
          >
            <h2 id="welcome-actions-title" className="sr-only">
              {copy.welcome.actionsLabel}
            </h2>

            {linkFailed ? (
              <Alert
                tone="danger"
                title={copy.welcome.linkErrorTitle}
                action={
                  <ActionLink href="/welcome" variant="secondary">
                    {copy.welcome.linkErrorAction}
                  </ActionLink>
                }
              >
                {copy.welcome.linkErrorBody}
              </Alert>
            ) : null}

            {ageFloor ? (
              <Alert tone="warning" title={copy.welcome.ageFloorTitle}>
                {copy.welcome.ageFloorBody}
              </Alert>
            ) : null}

            <div className="flex flex-col gap-3">
              <ActionLink href="/age" fullWidth>
                {copy.welcome.createAccount}
              </ActionLink>
              <ActionLink href={signInHref} variant="secondary" fullWidth>
                {copy.welcome.signIn}
              </ActionLink>
            </div>

            {next === null ? null : (
              <p className="text-caption text-text-secondary">{copy.welcome.nextHint}</p>
            )}

            <p className="border-t border-border pt-4 text-caption text-text-secondary">
              {copy.welcome.privacyNote}
            </p>
          </section>
        </div>
      </div>

      <ConnectionNotice
        title={copy.welcome.offlineTitle}
        body={copy.welcome.offlineBody}
      />
    </main>
  );
}
