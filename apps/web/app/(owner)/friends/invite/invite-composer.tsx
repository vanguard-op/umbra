"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useTransition, type FormEvent } from "react";

import {
  Alert,
  Badge,
  Button,
  Dialog,
  Skeleton,
  TextField,
} from "../../../../components/primitives";
import type { BadgeTone } from "../../../../components/primitives";
import buttonStyles from "../../../../components/primitives/button.module.css";
import { cx } from "../../../../lib/cn";
import type { components } from "../../../../lib/api/schema";

import { createInviteAction } from "../actions";
import type { ActionFailureCode } from "../action-types";
import { inviteCopy } from "../copy";
import { formatDate, isExpired, isValidEmail } from "../format";
import { OfflineNotice } from "../offline-notice";
import { useOnline } from "../use-online";

type InviteViewItem = components["schemas"]["InviteView"];

const STATUS_TONE: Readonly<Record<InviteViewItem["status"], BadgeTone>> = {
  pending: "accent",
  resolved: "success",
  expired: "warning",
  revoked: "neutral",
};

export interface InviteComposerProps {
  invites: readonly InviteViewItem[];
  invitesError: boolean;
  locale?: string;
}

/**
 * Screen 11: the invite link and its copy action (FEAT-003, Flow 2 steps 2–4).
 *
 * The plaintext token lives only in this component's state: C-001 returns it once, so it is never
 * put in a URL, a server log, or browser storage. Creating a link emits EVT-005 at the gateway; the
 * screen does not re-dispatch it. Offline disables every write but leaves an existing link copyable.
 */
export function InviteComposer({ invites, invitesError, locale }: InviteComposerProps) {
  const [created, setCreated] = useState<{ url: string; expiresAt: string } | null>(null);
  const [creating, startCreating] = useTransition();
  const [createFailure, setCreateFailure] = useState<ActionFailureCode | null>(null);
  const [copied, setCopied] = useState(false);
  const [copyFailed, setCopyFailed] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);
  const [shareUnavailable, setShareUnavailable] = useState(false);
  const [email, setEmail] = useState("");
  const [emailError, setEmailError] = useState<string | null>(null);
  const [emailFailure, setEmailFailure] = useState<ActionFailureCode | null>(null);
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [emailSending, startEmail] = useTransition();
  const online = useOnline();
  const router = useRouter();

  const expired = created !== null && isExpired(created.expiresAt);

  const create = () => {
    if (!online || creating) return;
    setCreateFailure(null);
    setCopied(false);
    setCopyFailed(false);
    startCreating(async () => {
      try {
        const result = await createInviteAction();
        if (!result.ok) {
          setCreateFailure(result.code);
          return;
        }
        setCreated({
          url: `${window.location.origin}/invite/${encodeURIComponent(result.token)}`,
          expiresAt: result.invite.expiresAt,
        });
        router.refresh();
      } catch {
        setCreateFailure("error");
      }
    });
  };

  const copy = async () => {
    if (created === null) return;
    try {
      if (navigator.clipboard === undefined) throw new Error("Clipboard is unavailable.");
      await navigator.clipboard.writeText(created.url);
      setCopied(true);
      setCopyFailed(false);
    } catch {
      setCopied(false);
      setCopyFailed(true);
    }
  };

  const share = async () => {
    if (created === null) return;
    if (typeof navigator.share !== "function") {
      setShareUnavailable(true);
      return;
    }
    try {
      await navigator.share({
        title: inviteCopy.shareSheet.title,
        text: inviteCopy.shareSheet.body,
        url: created.url,
      });
      setShareOpen(false);
    } catch {
      // The recipient dismissed the sheet or the platform refused it; the copy fallback stays open.
    }
  };

  const sendEmail = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!online || emailSending) return;

    const candidate = email.trim();
    if (!isValidEmail(candidate)) {
      setEmailError(inviteCopy.email.invalid);
      return;
    }

    setEmailError(null);
    setEmailFailure(null);
    setSentTo(null);
    startEmail(async () => {
      try {
        const result = await createInviteAction({ invitedEmail: candidate });
        if (!result.ok) {
          if (result.code === "invalid") setEmailError(inviteCopy.email.invalid);
          else setEmailFailure(result.code);
          return;
        }
        setSentTo(candidate);
        setEmail("");
        router.refresh();
      } catch {
        setEmailFailure("error");
      }
    });
  };

  return (
    <div className="flex flex-col gap-6">
      <OfflineNotice title={inviteCopy.offline.title} body={inviteCopy.offline.body} />

      <section
        aria-labelledby="invite-link-heading"
        className="flex flex-col gap-4 rounded-lg border border-border bg-surface-secondary p-5 shadow-1"
      >
        <div>
          <h2 id="invite-link-heading" className="font-display text-heading-2">
            {inviteCopy.linkHeading}
          </h2>
          <p className="mt-1 font-body text-caption text-text-secondary">
            {created === null ? inviteCopy.empty.body : inviteCopy.linkReady}
          </p>
        </div>

        {creating ? (
          <div className="flex flex-col gap-3" aria-busy="true">
            <Skeleton className="h-12 w-full" />
            <div className="flex gap-2">
              <Skeleton className="h-11 w-32" />
              <Skeleton className="h-11 w-24" />
            </div>
          </div>
        ) : created === null ? (
          <>
            <TextField
              label={inviteCopy.linkLabel}
              value=""
              readOnly
              disabled
              placeholder={inviteCopy.linkPlaceholder}
            />
            <div className="flex flex-wrap items-center gap-2">
              <Button disabled>{inviteCopy.copy}</Button>
              <Button onClick={create} disabled={!online}>
                {inviteCopy.create}
              </Button>
            </div>
          </>
        ) : expired ? (
          <>
            <TextField label={inviteCopy.linkLabel} value={created.url} readOnly />
            <p className="font-body text-caption text-clay-700">{inviteCopy.expired}</p>
            <div>
              <Button onClick={create} disabled={!online}>
                {inviteCopy.regenerate}
              </Button>
            </div>
          </>
        ) : (
          <>
            <TextField
              label={inviteCopy.linkLabel}
              value={created.url}
              readOnly
              onFocus={(event) => event.currentTarget.select()}
            />
            <div className="flex flex-wrap items-center gap-2">
              <Button onClick={() => void copy()}>{inviteCopy.copy}</Button>
              <Button
                variant="secondary"
                onClick={() => {
                  setShareUnavailable(false);
                  setShareOpen(true);
                }}
              >
                {inviteCopy.share}
              </Button>
            </div>
            {copied ? (
              <p role="status" className="font-body text-caption text-sage-700">
                {inviteCopy.copied}
              </p>
            ) : null}
            {copyFailed ? <Alert tone="warning" title={inviteCopy.copyError} /> : null}
          </>
        )}

        {createFailure === null ? null : (
          <Alert
            tone="danger"
            title={inviteCopy.actionErrors[createFailure]}
            action={
              <Button variant="outline" onClick={create} disabled={!online}>
                {inviteCopy.errors.retry}
              </Button>
            }
          >
            {inviteCopy.errors.body}
          </Alert>
        )}
      </section>

      <section className="rounded-md border border-border bg-surface p-4">
        <h2 className="font-display text-heading-2">{inviteCopy.email.heading}</h2>
        <form
          className="mt-3 flex flex-col gap-3 tablet:flex-row tablet:items-end"
          onSubmit={sendEmail}
        >
          <TextField
            className="min-w-0 flex-1"
            label={inviteCopy.email.field}
            type="email"
            name="invitedEmail"
            value={email}
            onChange={(event) => {
              setEmail(event.target.value);
              if (emailError !== null) setEmailError(null);
            }}
            placeholder={inviteCopy.email.placeholder}
            autoComplete="email"
            error={emailError ?? undefined}
            disabled={!online || emailSending}
          />
          <Button
            type="submit"
            variant="secondary"
            loading={emailSending}
            disabled={!online || emailSending}
          >
            {inviteCopy.email.action}
          </Button>
        </form>
        {sentTo === null ? null : (
          <p role="status" className="mt-3 font-body text-caption text-sage-700">
            {inviteCopy.email.success(sentTo)}
          </p>
        )}
        {emailFailure === null ? null : (
          <Alert className="mt-3" tone="danger" title={inviteCopy.actionErrors[emailFailure]}>
            {inviteCopy.errors.body}
          </Alert>
        )}
      </section>

      <section aria-labelledby="recent-invites-heading" className="flex flex-col gap-3">
        <h2 id="recent-invites-heading" className="font-display text-heading-1">
          {inviteCopy.recent.heading}
        </h2>
        {invitesError ? (
          <Alert
            tone="danger"
            title={inviteCopy.errors.recentTitle}
            action={
              <Link
                href="/friends/invite"
                className={cx(buttonStyles.button, buttonStyles.outline)}
              >
                {inviteCopy.errors.retry}
              </Link>
            }
          >
            {inviteCopy.errors.body}
          </Alert>
        ) : invites.length === 0 ? (
          <p className="font-body text-body text-text-secondary">{inviteCopy.recent.empty}</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {invites.map((invite) => (
              <li
                key={invite.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border px-4 py-3"
              >
                <div className="flex min-w-0 flex-col">
                  <p className="truncate font-body text-label font-medium text-text-primary">
                    {invite.invitedEmail ?? inviteCopy.recent.fallback}
                  </p>
                  {invite.status === "pending" ? (
                    <p className="font-body text-caption text-text-secondary">
                      {inviteCopy.recent.expires(formatDate(invite.expiresAt, locale))}
                    </p>
                  ) : invite.status === "expired" ? (
                    <p className="font-body text-caption text-text-secondary">
                      {inviteCopy.recent.expiredAt(formatDate(invite.expiresAt, locale))}
                    </p>
                  ) : null}
                </div>
                <Badge tone={STATUS_TONE[invite.status]}>
                  {inviteCopy.recent.status[invite.status]}
                </Badge>
              </li>
            ))}
          </ul>
        )}
      </section>

      <Dialog
        open={shareOpen}
        onClose={() => setShareOpen(false)}
        title={inviteCopy.shareSheet.title}
        className="m-auto"
        footer={
          <Button variant="secondary" onClick={() => setShareOpen(false)}>
            {inviteCopy.shareSheet.close}
          </Button>
        }
      >
        <div className="flex flex-col gap-3">
          <p>{inviteCopy.shareSheet.body}</p>
          {shareUnavailable ? (
            <Alert tone="warning" title={inviteCopy.shareSheet.unsupported} />
          ) : null}
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => void share()} disabled={created === null}>
              {inviteCopy.shareSheet.action}
            </Button>
            <Button variant="outline" onClick={() => void copy()} disabled={created === null}>
              {inviteCopy.copy}
            </Button>
          </div>
          {shareOpen && copied ? (
            <p role="status" className="font-body text-caption text-sage-700">
              {inviteCopy.copied}
            </p>
          ) : null}
        </div>
      </Dialog>
    </div>
  );
}
