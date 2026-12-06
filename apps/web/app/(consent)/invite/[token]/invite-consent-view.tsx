import type { ReactNode } from "react";

import { ButtonLink, Skeleton } from "@/components/primitives";

import { ConsentForm } from "./consent-form";
import { consentRouteCopy } from "./copy";
import { SwitchAccountButton } from "./switch-account-button";

export type InviteViewState =
  | { readonly kind: "invalid" }
  | { readonly kind: "error"; readonly retryHref: string }
  | { readonly kind: "signed-out"; readonly token: string; readonly inviterName: string }
  | { readonly kind: "pending-age"; readonly token: string; readonly inviterName: string }
  | {
      readonly kind: "own";
      readonly token: string;
      readonly inviterName: string;
      readonly viewerName: string;
    }
  | {
      readonly kind: "consent";
      readonly token: string;
      readonly inviterName: string;
      readonly viewerName: string;
      readonly expiresAt: string;
    };

interface RequestSummaryProps {
  readonly inviterName: string;
}

function RequestSummary({ inviterName }: RequestSummaryProps) {
  return (
    <div className="flex flex-col gap-2 border-l-2 border-dusk-300 pl-4">
      <p className="text-caption text-text-secondary">{consentRouteCopy.consent.requestLabel}</p>
      <h2 className="font-display text-heading-2 text-text-primary">{inviterName}</h2>
      <p className="text-body text-text-secondary">
        {consentRouteCopy.consent.requestBody}
      </p>
    </div>
  );
}

function Frame({ children }: { readonly children: ReactNode }) {
  return (
    <section className="flex flex-col gap-5 py-4 tablet:py-6">{children}</section>
  );
}

function Heading({ title, body }: { readonly title: string; readonly body?: string }) {
  return (
    <div className="flex flex-col gap-3">
      <p className="text-caption text-text-secondary">{consentRouteCopy.eyebrow}</p>
      <h1 className="text-display-2 text-text-primary">{title}</h1>
      {body === undefined ? null : (
        <p className="text-body-lg text-text-secondary">{body}</p>
      )}
    </div>
  );
}

/** The route's declared states; the page supplies the context each one needs. */
export function InviteConsentView({ state }: { readonly state: InviteViewState }) {
  switch (state.kind) {
    case "invalid":
      return (
        <Frame>
          <Heading title={consentRouteCopy.invalid.title} body={consentRouteCopy.invalid.body} />
          <div>
            <ButtonLink href="/welcome" variant="outline">
              {consentRouteCopy.invalid.action}
            </ButtonLink>
          </div>
        </Frame>
      );

    case "error":
      return (
        <Frame>
          <Heading title={consentRouteCopy.error.title} body={consentRouteCopy.error.body} />
          <div>
            <ButtonLink href={state.retryHref} variant="outline">
              {consentRouteCopy.error.retry}
            </ButtonLink>
          </div>
        </Frame>
      );

    case "signed-out":
      return (
        <Frame>
          <Heading
            title={consentRouteCopy.signedOut.title(state.inviterName)}
            body={consentRouteCopy.signedOut.body}
          />
          <RequestSummary inviterName={state.inviterName} />
          <div className="flex flex-col gap-3">
            <ButtonLink
              href={`/welcome?next=${encodeURIComponent(`/invite/${state.token}`)}`}
              className="w-full tablet:w-auto"
            >
              {consentRouteCopy.signedOut.action}
            </ButtonLink>
            <p className="text-caption text-text-secondary">{consentRouteCopy.signedOut.note}</p>
          </div>
        </Frame>
      );

    case "pending-age":
      return (
        <Frame>
          <Heading
            title={consentRouteCopy.pendingAge.title}
            body={consentRouteCopy.pendingAge.body}
          />
          <RequestSummary inviterName={state.inviterName} />
          <div>
            <ButtonLink
              href={`/age?next=${encodeURIComponent(`/invite/${state.token}`)}`}
              className="w-full tablet:w-auto"
            >
              {consentRouteCopy.pendingAge.action}
            </ButtonLink>
          </div>
        </Frame>
      );

    case "own":
      return (
        <Frame>
          <Heading
            title={consentRouteCopy.own.title}
            body={consentRouteCopy.own.body}
          />
          <RequestSummary inviterName={state.inviterName} />
          <div className="flex flex-col items-start gap-3">
            <ButtonLink href="/friends/invite" variant="outline">
              {consentRouteCopy.own.action}
            </ButtonLink>
            <p className="text-caption text-text-secondary">
              {consentRouteCopy.consent.signedInAs(state.viewerName)}
            </p>
            <SwitchAccountButton
              returnTo={`/invite/${state.token}`}
              label={consentRouteCopy.own.switch}
            />
          </div>
        </Frame>
      );

    case "consent":
      return (
        <ConsentForm
          token={state.token}
          inviterName={state.inviterName}
          viewerName={state.viewerName}
          expiresAt={state.expiresAt}
        />
      );
  }
}

/** Route-level loading state in the shape of the consent screen (Screen 10, Loading). */
export function InviteConsentLoading() {
  return (
    <section
      className="flex flex-col gap-7 py-4 tablet:py-6 desktop:py-8"
      role="status"
      aria-live="polite"
      aria-busy="true"
    >
      <span className="sr-only">{consentRouteCopy.loading}</span>
      <div className="flex flex-col gap-3">
        <Skeleton shape="text" className="w-24" />
        <Skeleton shape="block" className="h-8 w-4/5" />
        <Skeleton shape="text" className="w-full" />
      </div>
      <div className="flex flex-col gap-3">
        <Skeleton shape="block" className="h-8 w-full" />
        <Skeleton shape="block" className="h-8 w-full" />
        <Skeleton shape="block" className="h-8 w-full" />
      </div>
    </section>
  );
}
