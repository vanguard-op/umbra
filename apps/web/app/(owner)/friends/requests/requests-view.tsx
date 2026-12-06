"use client";

/**
 * Screen 10, Friend Requests. The consent choice owns the screen and starts at one-time contact;
 * the request card and its details sheet support that decision (Screen 10 → Visual Focus).
 */
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId, useState, useTransition } from "react";

import {
  Alert,
  Badge,
  Button,
  ButtonLink,
  Dialog,
  Icon,
  buttonClassName,
} from "../../../../components/primitives";
import { cx } from "../../../../lib/cn";
import { focusRing } from "../../../../components/primitives/focus";

import { decideFriendshipAction } from "../actions";
import {
  consentChoiceCopy,
  consentDetailsCopy,
  requestsCopy,
  type ConsentChoice,
} from "../copy";
import { useOnline } from "../use-online";
import { OfflineNotice, RetryButton } from "../../home/notices";

const CHOICES: readonly ConsentChoice[] = ["one_time", "persistent", "none"];

export interface RequestItemView {
  readonly friendshipId: string;
  readonly name: string;
  readonly initials: string;
}

export interface OutgoingItemView {
  readonly friendshipId: string;
  readonly name: string;
  readonly initials: string;
}

export interface FriendRequestsViewProps {
  readonly incoming: readonly RequestItemView[];
  readonly outgoing: readonly OutgoingItemView[];
  readonly loadError: boolean;
}

type Outcome = "resolved" | "closed";

function actionError(code: string): string {
  const errors = requestsCopy.actionErrors as Readonly<Record<string, string>>;
  return errors[code] ?? requestsCopy.actionErrors.error;
}

/** One request card. Its consent choice is the one dominant control on the screen. */
export function RequestCard({ request }: { readonly request: RequestItemView }) {
  const router = useRouter();
  const online = useOnline();
  const [choice, setChoice] = useState<ConsentChoice>("one_time");
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [, startTransition] = useTransition();
  const groupName = useId();

  async function decide(accept: boolean) {
    setBusy(true);
    setError(null);
    const result = await decideFriendshipAction({
      friendshipId: request.friendshipId,
      accept,
      shadowConsent: accept ? choice : "none",
    });
    setBusy(false);

    if (!result.ok) {
      setError(actionError(result.code));
      return;
    }
    setOutcome(accept ? "resolved" : "closed");
    startTransition(() => {
      router.refresh();
    });
  }

  if (outcome !== null) {
    const copy = outcome === "resolved" ? requestsCopy.resolved : requestsCopy.closed;
    return (
      <Alert
        tone={outcome === "resolved" ? "success" : "info"}
        title={copy.title}
        action={<ButtonLink href="/friends">{copy.action}</ButtonLink>}
        className="p-5"
      >
        {copy.body}
      </Alert>
    );
  }

  return (
    <section
      aria-labelledby={`request-${request.friendshipId}`}
      className="flex flex-col gap-5 rounded-md border border-border bg-surface p-5 tablet:p-6"
    >
      <div className="flex items-start gap-3">
        <span
          aria-hidden="true"
          className="flex size-button-height shrink-0 items-center justify-center rounded-full bg-dusk-100 font-mono text-caption text-dusk-700"
        >
          {request.initials}
        </span>
        <div className="flex min-w-0 flex-col gap-1">
          <h2
            id={`request-${request.friendshipId}`}
            className="text-heading-2 text-text-primary"
          >
            {requestsCopy.incoming(request.name)}
          </h2>
          <p className="text-body text-text-secondary">{requestsCopy.incomingBody}</p>
        </div>
      </div>

      <fieldset className="flex flex-col gap-2">
        <legend className="pb-2 text-label text-text-primary">
          {requestsCopy.consentLegend}
        </legend>
        {CHOICES.map((candidate) => {
          const selected = choice === candidate;
          const option = consentChoiceCopy[candidate];
          return (
            <label
              key={candidate}
              className={cx(
                "flex cursor-pointer items-start gap-3 rounded-md border p-4 transition-colors duration-150 motion-reduce:transition-none",
                selected
                  ? "border-dusk-500 bg-dusk-100"
                  : "border-border bg-surface hover:bg-surface-secondary",
                !online && "cursor-not-allowed opacity-60",
              )}
            >
              <input
                type="radio"
                name={groupName}
                value={candidate}
                checked={selected}
                disabled={!online}
                onChange={() => setChoice(candidate)}
                className={cx("mt-1 size-icon-sm accent-dusk-700", focusRing)}
              />
              <span className="flex min-w-0 flex-col gap-1">
                <span className="text-label text-text-primary">{option.label}</span>
                <span className="text-caption text-text-secondary">{option.description}</span>
              </span>
            </label>
          );
        })}
      </fieldset>

      <div>
        <Button variant="ghost" onClick={() => setDetailsOpen(true)}>
          <Icon name="info" size="sm" />
          {requestsCopy.detailsTrigger}
        </Button>
      </div>

      {online ? null : (
        <p role="status" className="text-caption text-text-secondary">
          {requestsCopy.offline.body}
        </p>
      )}

      {error === null ? null : (
        <Alert tone="error" title={requestsCopy.errors.title}>
          {error}
        </Alert>
      )}

      <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-end">
        <Button variant="ghost" disabled={busy || !online} onClick={() => void decide(false)}>
          {requestsCopy.decline}
        </Button>
        <Button isPending={busy} disabled={!online} onClick={() => void decide(true)}>
          {requestsCopy.accept[choice]}
        </Button>
      </div>

      <Dialog
        open={detailsOpen}
        onClose={() => setDetailsOpen(false)}
        title={consentDetailsCopy.title}
        description={consentDetailsCopy.intro}
        dismissLabel={consentDetailsCopy.close}
        footer={
          <Button variant="outline" onClick={() => setDetailsOpen(false)}>
            {consentDetailsCopy.close}
          </Button>
        }
      >
        <section className="flex flex-col gap-2">
          <h3 className="text-heading-2 text-text-primary">{consentDetailsCopy.allowedHeading}</h3>
          <ul className="flex list-disc flex-col gap-1 pl-5 text-body text-text-secondary">
            {consentDetailsCopy.allowed.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </section>
        <section className="flex flex-col gap-2">
          <h3 className="text-heading-2 text-text-primary">{consentDetailsCopy.limitsHeading}</h3>
          <p className="text-body text-text-secondary">{consentDetailsCopy.limits}</p>
        </section>
        <section className="flex flex-col gap-2">
          <h3 className="text-heading-2 text-text-primary">{consentDetailsCopy.stopHeading}</h3>
          <p className="text-body text-text-secondary">{consentDetailsCopy.stop}</p>
        </section>
      </Dialog>
    </section>
  );
}

export function FriendRequestsView({
  incoming,
  outgoing,
  loadError,
}: FriendRequestsViewProps) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6">
      <header className="flex flex-col gap-3">
        <Link href="/friends" className={cx(buttonClassName("ghost"), "-ml-3 self-start px-3")}>
          <Icon name="chevron-left" size="sm" />
          {requestsCopy.back}
        </Link>
        <div className="flex flex-col gap-2">
          <h1 className="text-display-2 text-text-primary">{requestsCopy.title}</h1>
          <p className="text-body text-text-secondary">{requestsCopy.subtitle}</p>
        </div>
      </header>

      <OfflineNotice title={requestsCopy.offline.title} body={requestsCopy.offline.body} />

      {loadError ? (
        <Alert
          tone="error"
          title={requestsCopy.errors.title}
          action={<RetryButton label={requestsCopy.errors.retry} />}
        >
          {requestsCopy.errors.body}
        </Alert>
      ) : incoming.length === 0 ? (
        <section className="flex flex-col gap-3 py-4">
          <h2 className="text-heading-2 text-text-primary">{requestsCopy.empty.title}</h2>
          <p className="text-body text-text-secondary">{requestsCopy.empty.body}</p>
          <div>
            <ButtonLink variant="outline" href="/friends">
              {requestsCopy.empty.action}
            </ButtonLink>
          </div>
        </section>
      ) : (
        <div className="flex flex-col gap-6">
          {incoming.map((request) => (
            <RequestCard key={request.friendshipId} request={request} />
          ))}
        </div>
      )}

      {outgoing.length === 0 ? null : (
        <section aria-labelledby="outgoing-requests-heading" className="flex flex-col gap-2">
          <h2
            id="outgoing-requests-heading"
            className="text-heading-2 text-text-primary"
          >
            {requestsCopy.outgoingHeading}
          </h2>
          <ul className="flex flex-col border-t border-border">
            {outgoing.map((item) => (
              <li
                key={item.friendshipId}
                className="flex items-center justify-between gap-3 border-b border-border py-4"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <span
                    aria-hidden="true"
                    className="flex size-button-height shrink-0 items-center justify-center rounded-full bg-surface-secondary font-mono text-caption text-text-secondary"
                  >
                    {item.initials}
                  </span>
                  <span className="truncate text-label text-text-primary">
                    {requestsCopy.outgoing(item.name)}
                  </span>
                </div>
                <Badge tone="neutral">{requestsCopy.outgoingBadge}</Badge>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
