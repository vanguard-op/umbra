"use client";

/**
 * Screen 11, Invite Friend. The single-use link and its copy action own the screen; the email
 * alternative and the recent invitations stay quieter (Screen 11 → Visual Focus).
 *
 * C-001 returns the plaintext token once, at creation. It is kept in this composer's memory only:
 * never in the URL, browser storage, or a server log.
 */
import Link from "next/link";
import { useEffect, useState } from "react";

import {
  Alert,
  Badge,
  Button,
  Dialog,
  Field,
  Icon,
  Input,
  Skeleton,
  buttonClassName,
} from "../../../../components/primitives";
import { cx } from "../../../../lib/cn";
import type { components } from "../../../../lib/api/schema";

import { createInviteAction } from "../actions";
import type { ActionFailureCode } from "../action-types";
import { inviteCopy } from "../copy";
import { formatDate, isExpired, isValidEmail } from "../format";
import { useOnline } from "../use-online";
import { OfflineNotice, RetryButton } from "../../home/notices";

type InviteView = components["schemas"]["InviteView"];

export interface InviteFriendViewProps {
  readonly initialInvites: readonly InviteView[];
  readonly initialNow: string;
  readonly locale: string;
  readonly recentError: boolean;
}

type InviteStatus = InviteView["status"];

const STATUS_TONE: Readonly<Record<InviteStatus, "neutral" | "accent" | "success" | "warning">> = {
  pending: "accent",
  resolved: "success",
  expired: "warning",
  revoked: "neutral",
};

function actionError(code: ActionFailureCode): string {
  const errors = inviteCopy.actionErrors as Readonly<Record<string, string>>;
  return errors[code] ?? inviteCopy.actionErrors.error;
}

function sorted(invites: readonly InviteView[]): InviteView[] {
  return [...invites].sort(
    (first, second) => Date.parse(second.createdAt) - Date.parse(first.createdAt),
  );
}

function effectiveStatus(invite: InviteView, now: number): InviteStatus {
  return invite.status === "pending" && isExpired(invite.expiresAt, new Date(now))
    ? "expired"
    : invite.status;
}

export function InviteFriendView({
  initialInvites,
  initialNow,
  locale,
  recentError,
}: InviteFriendViewProps) {
  const online = useOnline();
  const [invites, setInvites] = useState<InviteView[]>(() => sorted(initialInvites));
  const [token, setToken] = useState<string | null>(null);
  const [invite, setInvite] = useState<InviteView | null>(null);
  const [origin, setOrigin] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState<string | null>(null);
  const [email, setEmail] = useState("");
  const [emailBusy, setEmailBusy] = useState(false);
  const [emailError, setEmailError] = useState<string | null>(null);
  const [emailSuccess, setEmailSuccess] = useState<string | null>(null);
  const [shareOpen, setShareOpen] = useState(false);
  const [canShare, setCanShare] = useState(false);
  const [now, setNow] = useState(() => Date.parse(initialNow));

  useEffect(() => {
    setOrigin(window.location.origin);
    setCanShare(typeof navigator.share === "function");
    setNow(Date.now());
    const timer = window.setInterval(() => setNow(Date.now()), 60_000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!copied) return;
    const timer = window.setTimeout(() => setCopied(false), 5_000);
    return () => window.clearTimeout(timer);
  }, [copied]);

  const link = token === null || origin === null ? "" : `${origin}/invite/${token}`;
  const expired = invite !== null && isExpired(invite.expiresAt, new Date(now));

  function addInvite(next: InviteView) {
    setInvites((current) => sorted([next, ...current.filter((item) => item.id !== next.id)]));
  }

  async function createLink() {
    setCreating(true);
    setCreateError(null);
    setCopyError(null);
    setCopied(false);
    const result = await createInviteAction({});
    setCreating(false);
    if (!result.ok) {
      setCreateError(actionError(result.code));
      return;
    }
    setToken(result.token);
    setInvite(result.invite);
    addInvite(result.invite);
  }

  async function copyLink() {
    if (link.length === 0) return;
    try {
      if (navigator.clipboard === undefined) throw new Error("No clipboard");
      await navigator.clipboard.writeText(link);
      setCopied(true);
      setCopyError(null);
    } catch {
      setCopyError(inviteCopy.copyError);
      const field = document.getElementById("invite-link");
      if (field instanceof HTMLInputElement) {
        field.focus();
        field.select();
      }
    }
  }

  async function sendEmailInvite() {
    const candidate = email.trim();
    if (!isValidEmail(candidate)) {
      setEmailError(inviteCopy.email.invalid);
      return;
    }
    setEmailBusy(true);
    setEmailError(null);
    setEmailSuccess(null);
    const result = await createInviteAction({ invitedEmail: candidate });
    setEmailBusy(false);
    if (!result.ok) {
      setEmailError(actionError(result.code));
      return;
    }
    addInvite(result.invite);
    setEmail("");
    setEmailSuccess(inviteCopy.email.success(candidate));
  }

  async function shareLink() {
    if (link.length === 0) return;
    if (typeof navigator.share === "function") {
      try {
        await navigator.share({ title: inviteCopy.title, url: link });
        setShareOpen(false);
      } catch {
        // A dismissed share sheet is a normal close, not an error.
      }
      return;
    }
    await copyLink();
    setShareOpen(false);
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8">
      <header className="flex flex-col gap-3">
        <Link href="/friends" className={cx(buttonClassName("ghost"), "-ml-3 self-start px-3")}>
          <Icon name="chevron-left" size="sm" />
          {inviteCopy.back}
        </Link>
        <div className="flex flex-col gap-2">
          <h1 className="text-display-2 text-text-primary">{inviteCopy.title}</h1>
          <p className="text-body text-text-secondary">{inviteCopy.subtitle}</p>
        </div>
      </header>

      <OfflineNotice title={inviteCopy.offline.title} body={inviteCopy.offline.body} />

      <section aria-labelledby="invite-link-heading" className="flex flex-col gap-4">
        <h2 id="invite-link-heading" className="text-heading-2 text-text-primary">
          {inviteCopy.linkHeading}
        </h2>

        {creating ? (
          <div className="flex flex-col gap-2" aria-busy="true">
            <Skeleton shape="block" className="h-input-height w-full" />
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" disabled>
                {inviteCopy.copy}
              </Button>
              <Skeleton shape="block" className="h-button-height w-32" />
            </div>
            <p role="status" aria-live="polite" className="sr-only">
              {inviteCopy.creating}
            </p>
          </div>
        ) : expired ? (
          <div className="flex flex-col gap-3">
            <Field id="invite-link" label={inviteCopy.linkLabel} hint={inviteCopy.expired}>
              {(control) => (
                <Input
                  {...control}
                  readOnly
                  value=""
                  placeholder={inviteCopy.expiredShort}
                  disabled
                />
              )}
            </Field>
            <div>
              <Button onClick={() => void createLink()} disabled={!online}>
                {inviteCopy.regenerate}
              </Button>
            </div>
          </div>
        ) : link.length > 0 ? (
          <>
            <Field id="invite-link" label={inviteCopy.linkLabel} hint={inviteCopy.linkReady}>
              {(control) => (
                <Input
                  {...control}
                  readOnly
                  value={link}
                  onFocus={(event) => event.currentTarget.select()}
                  onClick={(event) => event.currentTarget.select()}
                  className="font-mono text-caption"
                />
              )}
            </Field>

            <div className="flex flex-col gap-2 phablet:flex-row">
              <Button onClick={() => void copyLink()}>{inviteCopy.copy}</Button>
              <Button variant="secondary" onClick={() => setShareOpen(true)}>
                {inviteCopy.share}
              </Button>
            </div>
          </>
        ) : (
          <>
            <Field id="invite-link" label={inviteCopy.linkLabel} hint={inviteCopy.empty.body}>
              {(control) => (
                <Input
                  {...control}
                  readOnly
                  value=""
                  placeholder={inviteCopy.linkPlaceholder}
                  disabled
                />
              )}
            </Field>
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" disabled>
                {inviteCopy.copy}
              </Button>
              <Button
                onClick={() => void createLink()}
                isPending={creating}
                disabled={!online}
              >
                {inviteCopy.create}
              </Button>
            </div>
          </>
        )}

        {copied ? (
          <Alert tone="success" title={inviteCopy.copied}>
            {inviteCopy.linkReady}
          </Alert>
        ) : null}
        {copyError === null ? null : <Alert tone="error">{copyError}</Alert>}
        {createError === null ? null : (
          <Alert
            tone="error"
            title={inviteCopy.errors.createTitle}
            action={
              <Button variant="outline" onClick={() => void createLink()} disabled={!online}>
                {inviteCopy.errors.retry}
              </Button>
            }
          >
            {createError}
          </Alert>
        )}
      </section>

      <section aria-labelledby="invite-email-heading" className="flex flex-col gap-3 border-t border-border pt-6">
        <h2 id="invite-email-heading" className="text-heading-2 text-text-primary">
          {inviteCopy.email.heading}
        </h2>
        <form
          noValidate
          className="flex flex-col gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            void sendEmailInvite();
          }}
        >
          <Field
            id="invite-email"
            label={inviteCopy.email.field}
            {...(emailError === null ? {} : { error: emailError })}
          >
            {(control) => (
              <Input
                {...control}
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder={inviteCopy.email.placeholder}
                autoComplete="email"
                disabled={!online || emailBusy}
              />
            )}
          </Field>
          <div>
            <Button type="submit" variant="secondary" isPending={emailBusy} disabled={!online}>
              {inviteCopy.email.action}
            </Button>
          </div>
        </form>
        {emailSuccess === null ? null : (
          <Alert tone="success" title={emailSuccess}>
            {inviteCopy.email.heading}
          </Alert>
        )}
      </section>

      <section aria-labelledby="recent-invites-heading" className="flex flex-col gap-3">
        <h2 id="recent-invites-heading" className="text-heading-2 text-text-primary">
          {inviteCopy.recent.heading}
        </h2>
        {recentError ? (
          <Alert
            tone="error"
            title={inviteCopy.errors.recentTitle}
            action={<RetryButton label={inviteCopy.errors.retry} />}
          >
            {inviteCopy.errors.body}
          </Alert>
        ) : invites.length === 0 ? (
          <p className="text-body text-text-secondary">{inviteCopy.recent.empty}</p>
        ) : (
          <ul className="flex flex-col border-t border-border">
            {invites.map((item) => {
              const status = effectiveStatus(item, now);
              const formatted = formatDate(item.expiresAt, locale, new Date(now));
              const date =
                status === "resolved" && item.resolvedAt !== undefined
                  ? inviteCopy.recent.resolvedAt(
                      formatDate(item.resolvedAt, locale, new Date(now)),
                    )
                  : status === "expired"
                    ? inviteCopy.recent.expiredAt(formatted)
                    : inviteCopy.recent.expires(formatted);
              return (
                <li
                  key={item.id}
                  className="flex flex-col gap-1 border-b border-border py-4 phablet:flex-row phablet:items-center phablet:justify-between"
                >
                  <div className="flex min-w-0 flex-col gap-1">
                    <span className="truncate text-label text-text-primary">
                      {item.invitedEmail ?? inviteCopy.recent.fallback}
                    </span>
                    <span className="font-mono text-caption text-text-secondary">{date}</span>
                  </div>
                  <Badge tone={STATUS_TONE[status]}>{inviteCopy.recent.status[status]}</Badge>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <Dialog
        open={shareOpen}
        onClose={() => setShareOpen(false)}
        title={inviteCopy.shareSheet.title}
        description={inviteCopy.shareSheet.body}
        dismissLabel={inviteCopy.shareSheet.close}
        footer={
          <>
            <Button variant="ghost" onClick={() => setShareOpen(false)}>
              {inviteCopy.shareSheet.close}
            </Button>
            <Button onClick={() => void shareLink()}>
              {canShare ? inviteCopy.shareSheet.action : inviteCopy.copy}
            </Button>
          </>
        }
      >
        {canShare ? null : (
          <p className="text-body text-text-secondary">{inviteCopy.shareSheet.unsupported}</p>
        )}
      </Dialog>
    </div>
  );
}

