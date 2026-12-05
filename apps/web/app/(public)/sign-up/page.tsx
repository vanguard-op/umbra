import { sanitizeReturnPath } from "../../../lib/auth/return-path";

import { FlowHeader } from "../flow-header";
import { getOnboardingCopy } from "../onboarding-copy";

import { SignUpForm } from "./sign-up-form";

interface SignUpPageProps {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Screen 3: Create Account (`/sign-up`), FEAT-001.
 *
 * Welcome's Sign in link opens the same screen in sign-in mode because the specification declares no
 * separate sign-in destination. The mode is a view of the same account surface: the email, passkey,
 * and email-code operations all live on C-001's auth boundary.
 */
export default async function SignUpPage({ searchParams }: SignUpPageProps) {
  const copy = getOnboardingCopy();
  const params = await searchParams;
  const mode = firstValue(params.mode) === "sign-in" ? "sign-in" : "create";
  const next = sanitizeReturnPath(firstValue(params.next));

  return (
    <>
      <FlowHeader
        step={copy.signUp.step}
        stepCount={copy.signUp.stepCount}
        backHref={mode === "sign-in" ? "/welcome" : "/age"}
      />
      <main
        id="flow-main"
        className="mx-auto w-full max-w-5xl px-4 pb-12 pt-8 tablet:px-6 tablet:pt-10"
      >
        <SignUpForm initialMode={mode} {...(next === null ? {} : { next })} />
      </main>
    </>
  );
}
