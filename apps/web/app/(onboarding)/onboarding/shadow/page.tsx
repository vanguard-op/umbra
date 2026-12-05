import { redirect } from "next/navigation";

import nameCard from "../../../../../../.assets/name-card/master.png";

import { Alert } from "../../../../components/primitives";
import { ActionLink } from "../../../(public)/action-link";
import { FlowHeader } from "../../../(public)/flow-header";
import { getOnboardingCopy } from "../../../(public)/onboarding-copy";
import { getSessionApi } from "../../../../lib/api/server";

import { ShadowForm } from "./shadow-form";

/**
 * Screen 5: Shadow Introduction (`/onboarding/shadow`), FEAT-002/013 creation slice.
 *
 * The existing shadow supplies the name and tone the owner already has. The declared name-card
 * illustration comes from the asset ledger through a static import, so the page does not copy a
 * second version of the asset into `public/`.
 */
export default async function ShadowPage() {
  const session = await getSessionApi();
  if (session === null) redirect("/welcome?next=/onboarding/shadow");

  const shadow = await session.client.call("getCurrentShadow");
  const copy = getOnboardingCopy();

  return (
    <>
      <FlowHeader
        step={copy.shadow.step}
        stepCount={copy.shadow.stepCount}
        backHref="/onboarding/profile"
      />
      <main
        id="flow-main"
        className="mx-auto w-full max-w-5xl px-4 pb-12 pt-8 tablet:px-6 tablet:pt-10"
      >
        {shadow.ok ? (
          <ShadowForm
            initialName={shadow.data.name}
            initialTone={shadow.data.tone}
            illustrationSrc={nameCard.src}
          />
        ) : (
          <div className="mx-auto flex w-full max-w-xl flex-col gap-4">
            <h1 className="font-display text-display-2 text-text-primary">
              {copy.shadow.title}
            </h1>
            <Alert
              tone="danger"
              title={copy.shadow.loadErrorTitle}
              action={
                <ActionLink href="/onboarding/shadow" variant="secondary">
                  {copy.common.retry}
                </ActionLink>
              }
            >
              {copy.shadow.loadErrorBody}
            </Alert>
          </div>
        )}
      </main>
    </>
  );
}
