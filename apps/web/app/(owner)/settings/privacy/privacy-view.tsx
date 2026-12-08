"use client";

import { useEffect, useId, useState } from "react";

import { Alert } from "@/components/primitives/alert";
import {
  Button,
  ButtonLink,
  buttonClassName,
} from "@/components/primitives/button";
import { Dialog } from "@/components/primitives/dialog";
import { Card } from "@/components/primitives/surface";
import { useTelemetry } from "../../../../lib/telemetry";

import { privacyDataCopy } from "../copy";
import { ScreenHeader } from "../screen-header";
import { useOnline } from "../use-online";
import { DeletionConsequences, DeletionWindow } from "./privacy-sections";
import type { DeletionResult } from "./privacy-actions";

export interface PrivacyViewProps {
  /** The account read failed; the window still reads and deletion stays unavailable. */
  readonly loadFailed?: boolean;
  /** The account is already deleted and a surviving session opened the screen. */
  readonly pendingDeletion?: boolean;
  /** The session ended before the page rendered; every account-dependent action waits for sign-in. */
  readonly sessionEnded?: boolean;
  readonly onDelete: () => Promise<DeletionResult>;
  /** Clears the local session for an account that is already deleted. */
  readonly onEndSession: () => Promise<void>;
  /** Clears an expired session and returns the owner to sign-in, coming back to this screen. */
  readonly onSignIn: () => Promise<void>;
}

/**
 * Screen 24: Privacy and Data (FEAT-015, Flow 8).
 *
 * The deletion window and the consequences own the screen; the copy request and the destructive
 * action stay quieter beneath them. The copy request opens the privacy contact and states what the
 * request must include. Deletion asks for one explicit confirmation, then reports the accepted
 * request before the session ends and Welcome opens.
 */
export function PrivacyView({
  loadFailed = false,
  pendingDeletion = false,
  sessionEnded = false,
  onDelete,
  onEndSession,
  onSignIn,
}: PrivacyViewProps) {
  const telemetry = useTelemetry();
  const online = useOnline();
  const copyHeadingId = useId();
  const deleteHeadingId = useId();
  const [copyRequested, setCopyRequested] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [failed, setFailed] = useState(false);
  const [accepted, setAccepted] = useState(false);
  const [sessionExpired, setSessionExpired] = useState(false);

  const pending = pendingDeletion || accepted;
  const expired = sessionEnded || sessionExpired;
  const deleteDisabled = !online || loadFailed || pending || expired;

  // EVT-033: the owner starts a data-copy request through the privacy contact. The help stays
  // visible so the address and the response window are there when the mail app does not open.
  function requestCopy(): void {
    telemetry.dispatch("data_copy_requested", {});
    setCopyRequested(true);
  }

  function openConfirmation(): void {
    if (deleteDisabled) return;
    setFailed(false);
    setConfirming(true);
  }

  async function confirmDeletion(): Promise<void> {
    if (submitting) return;
    setSubmitting(true);
    setFailed(false);

    const result = await onDelete();
    setSubmitting(false);

    if (result.ok) {
      // EVT-034: the owner accepts the deletion request. A request another device already
      // accepted is not a second acceptance, so it does not fire the event.
      if (!result.alreadyPending) {
        telemetry.dispatch("account_deletion_requested", {});
      }
      setConfirming(false);
      setAccepted(true);
      return;
    }

    if (result.code === "unauthenticated") {
      setConfirming(false);
      setSessionExpired(true);
      return;
    }

    setFailed(true);
  }

  // Give the accepted request a moment to read, then end the session and open Welcome
  // (Screen 24 → Pending deletion).
  useEffect(() => {
    if (!accepted) return;
    const timer = window.setTimeout(() => {
      void onEndSession();
    }, 3000);
    return () => window.clearTimeout(timer);
  }, [accepted, onEndSession]);

  return (
    <div className="flex flex-col gap-8">
      <ScreenHeader
        backHref="/settings"
        backLabel={privacyDataCopy.back}
        title={privacyDataCopy.title}
        intro={privacyDataCopy.intro}
      />

      {online ? null : (
        <Alert tone="warning" title={privacyDataCopy.offline.title}>
          {privacyDataCopy.offline.body}
        </Alert>
      )}

      {loadFailed ? (
        <Alert
          tone="error"
          title={privacyDataCopy.loadError.title}
          action={
            <ButtonLink href="/settings/privacy" variant="outline">
              {privacyDataCopy.loadError.retry}
            </ButtonLink>
          }
        >
          {privacyDataCopy.loadError.body}
        </Alert>
      ) : null}

      {expired && !pending ? (
        <Alert
          tone="info"
          title={privacyDataCopy.sessionExpired.title}
          action={
            <form action={onSignIn}>
              <Button type="submit" variant="outline">
                {privacyDataCopy.sessionExpired.action}
              </Button>
            </form>
          }
        >
          {privacyDataCopy.sessionExpired.body}
        </Alert>
      ) : null}

      {pending ? (
        <Card
          as="section"
          aria-labelledby="pending-deletion-heading"
          className="flex flex-col gap-4"
        >
          <div role="status" aria-live="polite" className="flex flex-col gap-3">
            <h2
              id="pending-deletion-heading"
              className="font-display text-heading-1 text-text-primary"
            >
              {privacyDataCopy.pending.heading}
            </h2>
            <p className="max-w-2xl text-body-lg text-text-secondary">
              {privacyDataCopy.pending.body}
            </p>
          </div>
          <form action={onEndSession} className="w-fit">
            <Button type="submit" variant="secondary">
              {privacyDataCopy.pending.action}
            </Button>
          </form>
        </Card>
      ) : (
        <>
          <DeletionWindow />

          <div className="grid items-start gap-4 tablet:gap-6 desktop:grid-cols-2">
            <Card as="section" aria-labelledby={copyHeadingId} className="flex flex-col gap-4">
              <div className="flex flex-col gap-2">
                <h2
                  id={copyHeadingId}
                  className="font-display text-heading-2 text-text-primary"
                >
                  {privacyDataCopy.copy.heading}
                </h2>
                <p className="text-body text-text-secondary">{privacyDataCopy.copy.body}</p>
              </div>

              <a
                href={privacyDataCopy.copy.contactHref}
                onClick={requestCopy}
                className={buttonClassName("primary", "w-fit")}
              >
                {privacyDataCopy.copy.action}
              </a>
            </Card>

            <Card
              as="section"
              aria-labelledby={deleteHeadingId}
              className="flex flex-col gap-4"
            >
              <div className="flex flex-col gap-2">
                <h2
                  id={deleteHeadingId}
                  className="font-display text-heading-2 text-text-primary"
                >
                  {privacyDataCopy.delete.heading}
                </h2>
                <p className="text-body text-text-secondary">
                  {privacyDataCopy.delete.body}
                </p>
              </div>
              <Button
                variant="outline"
                className="w-fit"
                disabled={deleteDisabled}
                onClick={openConfirmation}
              >
                {privacyDataCopy.delete.action}
              </Button>
            </Card>
          </div>

          {copyRequested ? (
            <Alert tone="info" title={privacyDataCopy.copy.helpHeading}>
              <div className="flex max-w-2xl flex-col gap-2">
                <p>{privacyDataCopy.copy.requested}</p>
                <p>{privacyDataCopy.copy.helpBody}</p>
                <p className="flex flex-wrap items-baseline gap-2">
                  <span className="text-label text-dusk-900">
                    {privacyDataCopy.copy.contactLabel}
                  </span>
                  <a
                    href={privacyDataCopy.copy.contactHref}
                    className="break-words underline underline-offset-2"
                  >
                    {privacyDataCopy.copy.contactAddress}
                  </a>
                </p>
                <p>{privacyDataCopy.copy.response}</p>
              </div>
            </Alert>
          ) : null}
        </>
      )}

      <Dialog
        open={confirming}
        onClose={() => {
          if (!submitting) setConfirming(false);
        }}
        title={privacyDataCopy.delete.dialogTitle}
        description={privacyDataCopy.delete.dialogBody}
        dismissLabel={privacyDataCopy.delete.close}
        footer={
          <>
            <Button
              variant="ghost"
              disabled={submitting}
              onClick={() => setConfirming(false)}
            >
              {privacyDataCopy.delete.cancel}
            </Button>
            <Button
              variant="destructive"
              isPending={submitting}
              disabled={!online || submitting}
              onClick={() => {
                void confirmDeletion();
              }}
            >
              {submitting
                ? privacyDataCopy.delete.submitting
                : privacyDataCopy.delete.confirm}
            </Button>
          </>
        }
      >
        <DeletionConsequences />
        <div className="flex flex-col gap-2 text-body text-text-secondary">
          <p>{privacyDataCopy.delete.signedOut}</p>
          <p>{privacyDataCopy.delete.reports}</p>
          <p className="text-label text-text-primary">
            {privacyDataCopy.delete.irreversible}
          </p>
        </div>
        {failed ? (
          <Alert tone="error" title={privacyDataCopy.delete.failedTitle}>
            {privacyDataCopy.delete.failedBody}
          </Alert>
        ) : null}
        {online ? null : (
          <p className="text-caption text-text-secondary">
            {privacyDataCopy.offline.body}
          </p>
        )}
      </Dialog>
    </div>
  );
}
