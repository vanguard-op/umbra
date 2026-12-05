import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";
import { DEFAULT_AUTHENTICATED_PATH, ageDestinationFor } from "../../../lib/auth/return-path";

import { getOnboardingCopy } from "../onboarding-copy";
import { FlowHeader } from "../flow-header";

import { AgeForm } from "./age-form";

/**
 * Screen 2: Age Attestation (`/age`), FEAT-001.
 *
 * A signed-in pending account can reach this screen to finish its attestation, so the page reads
 * the session when one exists and asks the form for the pending copy. A signed-in account whose
 * status is already settled returns to Home, which is where the flow goes next. A signed-out
 * visitor gets the public entry copy. The app bar names the step and returns to Welcome.
 */
export default async function AgePage() {
  const copy = getOnboardingCopy();
  const session = await getSessionApi();

  let pending = false;
  if (session !== null) {
    const user = await session.client.call("getCurrentUser");
    if (!user.ok) {
      // A signed-in account cannot attest without its status; send it inward instead of showing
      // the public entry copy to an owner who is already past this step.
      redirect(DEFAULT_AUTHENTICATED_PATH);
    }
    const destination = ageDestinationFor(user.data.status);
    if (destination !== null) redirect(destination);
    pending = true;
  }

  return (
    <>
      <FlowHeader step={copy.age.step} stepCount={copy.age.stepCount} backHref="/welcome" />
      <main
        id="flow-main"
        className="mx-auto w-full max-w-5xl px-4 pb-12 pt-8 tablet:px-6 tablet:pt-10"
      >
        <AgeForm pending={pending} />
      </main>
    </>
  );
}
