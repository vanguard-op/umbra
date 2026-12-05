import { getSessionApi } from "../../../lib/api/server";

import { getOnboardingCopy } from "../onboarding-copy";
import { FlowHeader } from "../flow-header";

import { AgeForm } from "./age-form";

/**
 * Screen 2: Age Attestation (`/age`), FEAT-001.
 *
 * A signed-in pending account can reach this screen to finish its attestation, so the page reads
 * the session when one exists and asks the form for the pending copy. A signed-out visitor gets the
 * public entry copy. The app bar names the step and returns to Welcome.
 */
export default async function AgePage() {
  const copy = getOnboardingCopy();
  const session = await getSessionApi();

  let pending = false;
  if (session !== null) {
    const user = await session.client.call("getCurrentUser");
    pending = user.ok && user.data.status === "pending";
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
