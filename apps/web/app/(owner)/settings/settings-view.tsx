"use client";

import Link from "next/link";
import { useId, useState, type FormEvent, type ReactNode } from "react";
import { useFormStatus } from "react-dom";

import { Alert } from "@/components/primitives/alert";
import { Button } from "@/components/primitives/button";
import { Dialog } from "@/components/primitives/dialog";
import { Icon, type IconName } from "@/components/primitives/icon";
import { focusRing } from "@/components/primitives/focus";
import { Card } from "@/components/primitives/surface";
import { cx } from "@/lib/cn";

import { ProfileSection } from "./profile-section";
import { NotificationSection } from "./notification-section";
import { ScreenHeader } from "./screen-header";
import { settingsCopy } from "./copy";
import { useOnline } from "./use-online";
import type { ProfileInput } from "./account-actions";
import type { NotificationInput } from "./notification-actions";
import type { ActionResult } from "./types";
import type { components } from "../../../lib/api/schema";

type UserView = components["schemas"]["UserView"];
type NotificationPreference = components["schemas"]["NotificationPreference"];

export interface SettingsViewProps {
  readonly user: UserView;
  readonly notification: NotificationPreference | null;
  readonly notificationFailed?: boolean;
  readonly onSaveProfile: (input: ProfileInput) => Promise<ActionResult>;
  readonly onSaveNotification: (input: NotificationInput) => Promise<ActionResult>;
  readonly onSignOut: () => Promise<void>;
  readonly onDeleteAccount: () => Promise<ActionResult>;
  /** Server-rendered Device section, streamed behind its own skeleton. */
  readonly devices?: ReactNode;
  /** Server-rendered Reports section, streamed behind its own skeleton. */
  readonly reports?: ReactNode;
}

interface PathRowProps {
  readonly href: string;
  readonly title: string;
  readonly body: string;
  readonly icon: IconName;
}

/** One quiet path out of Settings; the body names what the screen holds. */
function PathRow({ href, title, body, icon }: PathRowProps) {
  return (
    <Link
      href={href}
      className={cx(
        "flex min-h-button-height items-start gap-4 rounded-md px-3 py-4 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
        focusRing,
      )}
    >
      <Icon name={icon} size="lg" className="mt-1 text-dusk-500" />
      <span className="flex min-w-0 flex-1 flex-col gap-1">
        <span className="text-label text-text-primary">{title}</span>
        <span className="text-body text-text-secondary">{body}</span>
      </span>
      <Icon
        name="chevron-left"
        size="sm"
        className="mt-1 rotate-180 text-text-secondary"
      />
    </Link>
  );
}

function PathButton({
  title,
  body,
  icon,
  onClick,
}: {
  readonly title: string;
  readonly body: string;
  readonly icon: IconName;
  readonly onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cx(
        "flex min-h-button-height items-start gap-4 rounded-md px-3 py-4 text-left transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
        focusRing,
      )}
    >
      <Icon name={icon} size="lg" className="mt-1 text-dusk-500" />
      <span className="flex min-w-0 flex-1 flex-col gap-1">
        <span className="text-label text-text-primary">{title}</span>
        <span className="text-body text-text-secondary">{body}</span>
      </span>
      <Icon
        name="chevron-left"
        size="sm"
        className="mt-1 rotate-180 text-text-secondary"
      />
    </button>
  );
}

function SignOutButton() {
  const { pending } = useFormStatus();
  return (
    <Button type="submit" variant="secondary" isPending={pending}>
      {settingsCopy.signOut.label}
    </Button>
  );
}

/**
 * Screen 18: the owner profile and the notification choice lead; the paths to policy and memory,
 * the device list, the privacy controls, and sign-out stay quiet beneath them.
 *
 * The screen owns only the ephemeral form and dialog state; reads and writes stay with the server.
 */
export function SettingsView({
  user,
  notification,
  notificationFailed = false,
  onSaveProfile,
  onSaveNotification,
  onSignOut,
  onDeleteAccount,
  devices,
  reports,
}: SettingsViewProps) {
  const online = useOnline();
  const controlsHeadingId = useId();
  const [privacyOpen, setPrivacyOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteFailed, setDeleteFailed] = useState(false);

  async function confirmDelete(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (deleting) return;
    setDeleting(true);
    setDeleteFailed(false);
    const result = await onDeleteAccount();
    setDeleting(false);
    if (!result.ok) setDeleteFailed(true);
  }

  return (
    <div className="flex flex-col gap-8">
      <ScreenHeader
        backHref="/home"
        backLabel={settingsCopy.back}
        title={settingsCopy.title}
        intro={settingsCopy.intro}
      />

      {online ? null : (
        <Alert tone="warning" title={settingsCopy.offline.title}>
          {settingsCopy.offline.body}
        </Alert>
      )}

      {/* The profile and the notification choice are the screen's two visual focuses
          (Screen 18). Each keeps its own card, heading, and save action so they never
          read as one continuous form. */}
      <div className="grid items-start gap-4 tablet:gap-6 desktop:grid-cols-2">
        <div>
          <Card>
            <ProfileSection user={user} online={online} onSave={onSaveProfile} />
          </Card>
        </div>
        <div>
          <Card>
            <NotificationSection
              preference={notification}
              timeZone={user.timeZone}
              locale={user.locale}
              online={online}
              loadFailed={notificationFailed}
              onSave={onSaveNotification}
            />
          </Card>
        </div>
      </div>

      <section aria-labelledby={controlsHeadingId} className="flex flex-col gap-2 border-t border-border pt-6">
        <h2 id={controlsHeadingId} className="font-display text-heading-2 text-text-primary">
          {settingsCopy.controls.heading}
        </h2>
        <div className="flex flex-col">
          <PathRow
            href="/settings/policy"
            title={settingsCopy.controls.policy.title}
            body={settingsCopy.controls.policy.body}
            icon="check-circle"
          />
          <PathRow
            href="/settings/connections"
            title={settingsCopy.controls.connections.title}
            body={settingsCopy.controls.connections.body}
            icon="friends"
          />
          <PathRow
            href="/settings/memory"
            title={settingsCopy.controls.memory.title}
            body={settingsCopy.controls.memory.body}
            icon="conversations"
          />
          <PathButton
            title={settingsCopy.controls.privacy.title}
            body={settingsCopy.controls.privacy.action}
            icon="info"
            onClick={() => setPrivacyOpen(true)}
          />
        </div>
      </section>

      {devices}

      {reports}

      <section className="flex flex-col gap-3 border-t border-border pt-6">
        <p className="text-caption text-text-secondary">{settingsCopy.signOut.hint}</p>
        <form action={onSignOut} className="w-fit">
          <SignOutButton />
        </form>
      </section>

      <Dialog
        open={privacyOpen}
        onClose={() => setPrivacyOpen(false)}
        title={settingsCopy.privacy.heading}
        description={settingsCopy.privacy.intro}
        dismissLabel={settingsCopy.privacy.close}
        footer={
          <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-between">
            <Button variant="ghost" type="button" onClick={() => setPrivacyOpen(false)}>
              {settingsCopy.privacy.close}
            </Button>
            <Button
              variant="destructive"
              type="button"
              onClick={() => {
                setPrivacyOpen(false);
                setDeleteFailed(false);
                setDeleteOpen(true);
              }}
            >
              {settingsCopy.privacy.deleteLabel}
            </Button>
          </div>
        }
      >
        <p className="text-body text-text-secondary">{settingsCopy.privacy.deleteBody}</p>
      </Dialog>

      <Dialog
        open={deleteOpen}
        onClose={() => {
          if (!deleting) setDeleteOpen(false);
        }}
        title={settingsCopy.privacy.deleteDialogTitle}
        description={settingsCopy.privacy.deleteDialogBody}
        dismissLabel={settingsCopy.privacy.deleteCancel}
        footer={
          <div className="flex flex-col gap-2 phablet:flex-row phablet:justify-end">
            <Button
              variant="ghost"
              type="button"
              disabled={deleting}
              onClick={() => setDeleteOpen(false)}
            >
              {settingsCopy.privacy.deleteCancel}
            </Button>
            <form onSubmit={confirmDelete}>
              <Button
                type="submit"
                variant="destructive"
                isPending={deleting}
                disabled={!online || deleting}
              >
                {deleting ? settingsCopy.privacy.deleting : settingsCopy.privacy.deleteConfirm}
              </Button>
            </form>
          </div>
        }
      >
        {deleteFailed ? (
          <Alert tone="error">{settingsCopy.privacy.deleteError}</Alert>
        ) : null}
        {online ? null : (
          <p className="text-caption text-text-secondary">{settingsCopy.offline.body}</p>
        )}
      </Dialog>
    </div>
  );
}
