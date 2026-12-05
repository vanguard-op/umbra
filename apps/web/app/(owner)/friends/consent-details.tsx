"use client";

import { useState } from "react";

import { Button, Dialog } from "../../../components/primitives";

import { consentDetailsCopy } from "./copy";

export interface ConsentDetailsProps {
  /** The trigger label the screen names; the sheet never invents its own opener copy. */
  trigger: string;
}

/**
 * Consent details sheet shared by Screen 10 and the invite consent route (Flow 2, step 6).
 *
 * It is a native modal dialog: focus moves into it on open, Escape and the backdrop dismiss it, and
 * focus returns to the opener. The disclosure says what a shadow may ask, what it will not do, and
 * how the recipient stops it — the same words on both surfaces.
 */
export function ConsentDetails({ trigger }: ConsentDetailsProps) {
  const [open, setOpen] = useState(false);

  return (
    <>
      <Button variant="ghost" onClick={() => setOpen(true)}>
        {trigger}
      </Button>
      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title={consentDetailsCopy.title}
        className="m-auto"
        footer={
          <Button variant="secondary" onClick={() => setOpen(false)}>
            {consentDetailsCopy.close}
          </Button>
        }
      >
        <div className="flex flex-col gap-4">
          <p>{consentDetailsCopy.intro}</p>
          <section>
            <h3 className="font-body text-label font-medium text-text-primary">
              {consentDetailsCopy.allowedHeading}
            </h3>
            <ul className="mt-2 flex list-disc flex-col gap-1 pl-5">
              {consentDetailsCopy.allowed.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>
          <section>
            <h3 className="font-body text-label font-medium text-text-primary">
              {consentDetailsCopy.limitsHeading}
            </h3>
            <p className="mt-2">{consentDetailsCopy.limits}</p>
          </section>
          <section>
            <h3 className="font-body text-label font-medium text-text-primary">
              {consentDetailsCopy.stopHeading}
            </h3>
            <p className="mt-2">{consentDetailsCopy.stop}</p>
          </section>
        </div>
      </Dialog>
    </>
  );
}
