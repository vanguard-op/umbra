import { Button } from "@/components/primitives/button";
import { Card } from "@/components/primitives/surface";

import { privacyDataCopy } from "../copy";
import { ScreenHeader } from "../screen-header";
import { DeletionWindow } from "./privacy-sections";

/**
 * Screen 24 loading: the deletion window and both actions in place with the actions disabled.
 *
 * The account read decides only whether deletion is available, so the window itself never waits.
 */
export default function PrivacyLoading() {
  return (
    <div role="status" aria-live="polite" className="flex flex-col gap-8">
      <span className="sr-only">{privacyDataCopy.loading}</span>
      <div className="flex flex-col gap-8">
        <ScreenHeader
          backHref="/settings"
          backLabel={privacyDataCopy.back}
          title={privacyDataCopy.title}
          intro={privacyDataCopy.intro}
        />

        <DeletionWindow />

        <div className="grid items-start gap-4 tablet:gap-6 desktop:grid-cols-2">
          <Card as="section" className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <h2 className="font-display text-heading-2 text-text-primary">
                {privacyDataCopy.copy.heading}
              </h2>
              <p className="text-body text-text-secondary">{privacyDataCopy.copy.body}</p>
            </div>
            <Button className="w-fit" disabled>
              {privacyDataCopy.copy.action}
            </Button>
          </Card>

          <Card as="section" className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <h2 className="font-display text-heading-2 text-text-primary">
                {privacyDataCopy.delete.heading}
              </h2>
              <p className="text-body text-text-secondary">
                {privacyDataCopy.delete.body}
              </p>
            </div>
            <Button variant="outline" className="w-fit" disabled>
              {privacyDataCopy.delete.action}
            </Button>
          </Card>
        </div>
      </div>
    </div>
  );
}
