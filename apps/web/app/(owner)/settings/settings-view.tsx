"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, useTransition } from "react";

import {
  Alert,
  Button,
  Card,
  Dialog,
  SelectField,
  TextField,
} from "../../../components/primitives";
import type { components } from "../../../lib/api/schema";
import { useTelemetry } from "../../../lib/telemetry";
import { deleteAccountAction, signOutAction, updateProfileAction } from "./account-actions";
import { settingsCopy } from "./copy";
import { useOnline } from "./use-online";

const ANALYTICS_PREFERENCE_KEY = "umbra.analytics_consent";

const LOCALE_LABELS: Readonly<Record<"en-US" | "en-GB", string>> = {
  "en-US": "English (United States)",
  "en-GB": "English (United Kingdom)",
};

export interface SettingsViewProps {
  user?: components["schemas"]["UserView"];
  /** True when `GET /v1/users/me` failed; the rest of the shell stays usable. */
  failed: boolean;
  timeZones: readonly string[];
}

/**
 * Screen 18 (Phase 1 slice).
 *
 * The profile block owns the first view: it is the only region that changes how the owner appears
 * and how the shadow reads the clock. The Policy and Memory paths and the privacy controls sit
 * beside it as quieter surfaces. The notification and device sections are later phases.
 */
export function SettingsView({ user, failed, timeZones }: SettingsViewProps) {
  const router = useRouter();
  const pathname = usePathname();
  const telemetry = useTelemetry();
  const online = useOnline();

  const [displayName, setDisplayName] = useState(user?.displayName ?? "");
  const [locale, setLocale] = useState<"en-US" | "en-GB">(user?.locale ?? "en-US");
  const [timeZone, setTimeZone] = useState(user?.timeZone ?? "Etc/UTC");
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | undefined>();
  const [pending, startSave] = useTransition();

  const [analytics, setAnalytics] = useState(false);
  const [analyticsSaved, setAnalyticsSaved] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteError, setDeleteError] = useState<string | undefined>();
  const [deletePending, startDelete] = useTransition();

  useEffect(() => {
    let cancelled = false;
    // The provider's own effect writes the default consent on mount after child effects. Deferring
    // the stored browser preference lets it land last, so a returning owner keeps their choice.
    const handle = window.setTimeout(() => {
      if (cancelled) return;
      let stored: string | null = null;
      try {
        stored = window.localStorage.getItem(ANALYTICS_PREFERENCE_KEY);
      } catch {
        // Storage can be disabled; the default stays unchecked without blocking the screen.
      }
      if (stored !== "accepted" && stored !== "declined") return;
      const accepted = stored === "accepted";
      setAnalytics(accepted);
      telemetry.setConsent(accepted);
    }, 0);
    return () => {
      cancelled = true;
      window.clearTimeout(handle);
    };
  }, [telemetry]);

  const nameMissing = displayName.trim().length === 0;
  const canSave = user !== undefined && online && !pending && !nameMissing;

  const reauthenticate = () => {
    const next = encodeURIComponent(pathname);
    router.push(`/welcome?next=${next}`);
  };

  const submitProfile = () => {
    if (!canSave) return;
    setError(undefined);
    setSaved(false);
    startSave(async () => {
      const result = await updateProfileAction({ displayName, locale, timeZone });
      if (result.ok) {
        setSaved(true);
        router.refresh();
        return;
      }
      if (result.code === "unauthenticated") {
        reauthenticate();
        return;
      }
      setError(settingsCopy.profile.error);
    });
  };

  const changeAnalytics = (accepted: boolean) => {
    setAnalytics(accepted);
    setAnalyticsSaved(true);
    telemetry.setConsent(accepted);
    try {
      window.localStorage.setItem(
        ANALYTICS_PREFERENCE_KEY,
        accepted ? "accepted" : "declined",
      );
    } catch {
      // The preference still applies for this tab when storage is unavailable.
    }
  };

  const confirmDelete = () => {
    setDeleteError(undefined);
    startDelete(async () => {
      const result = await deleteAccountAction();
      if (!result.ok) {
        if (result.code === "unauthenticated") {
          reauthenticate();
          return;
        }
        setDeleteError(settingsCopy.privacy.deleteError);
      }
    });
  };

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-6 pb-16 tablet:pb-0">
      <header className="flex flex-col gap-2">
        <Link
          href="/home"
          className="w-fit rounded-sm font-body text-label text-dusk-700 underline-offset-4 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
        >
          {settingsCopy.back}
        </Link>
        <h1 className="font-display text-display-2">{settingsCopy.title}</h1>
        <p className="max-w-2xl font-body text-body text-text-secondary">
          {settingsCopy.intro}
        </p>
      </header>

      {online ? null : (
        <Alert tone="warning" title={settingsCopy.offline.title}>
          {settingsCopy.offline.body}
        </Alert>
      )}

      {failed ? (
        <Alert
          tone="danger"
          title={settingsCopy.loadError.title}
          action={
            <Link
              href="/settings"
              className="rounded-sm font-body text-label text-dusk-700 underline underline-offset-4"
            >
              {settingsCopy.loadError.retry}
            </Link>
          }
        >
          {settingsCopy.loadError.body}
        </Alert>
      ) : (
        <>
          <div className="grid items-start gap-6 desktop:grid-cols-3">
            <Card className="desktop:col-span-2">
              <section aria-labelledby="profile-heading" className="flex flex-col gap-4">
                <div>
                  <h2 id="profile-heading" className="font-display text-heading-2">
                    {settingsCopy.profile.heading}
                  </h2>
                  <p className="mt-1 font-body text-body text-text-secondary">
                    {settingsCopy.profile.intro}
                  </p>
                </div>

                <div className="flex flex-col gap-1">
                  <span className="font-body text-label font-medium text-text-primary">
                    {settingsCopy.profile.email}
                  </span>
                  <span className="font-body text-body text-text-primary">
                    {user?.email}
                  </span>
                  <span className="font-body text-caption text-text-secondary">
                    {settingsCopy.profile.emailHint}
                  </span>
                </div>

                <form
                  className="flex flex-col gap-4"
                  onSubmit={(event) => {
                    event.preventDefault();
                    submitProfile();
                  }}
                >
                  <TextField
                    label={settingsCopy.profile.displayName}
                    value={displayName}
                    maxLength={80}
                    autoComplete="name"
                    disabled={pending}
                    error={nameMissing ? settingsCopy.profile.displayNameError : undefined}
                    hint={
                      nameMissing ? undefined : settingsCopy.profile.displayNameHint
                    }
                    onChange={(event) => {
                      setDisplayName(event.target.value);
                      setSaved(false);
                    }}
                  />
                  <div className="grid gap-4 tablet:grid-cols-2">
                    <SelectField
                      label={settingsCopy.profile.locale}
                      value={locale}
                      disabled={pending}
                      onChange={(event) => {
                        setLocale(event.target.value === "en-GB" ? "en-GB" : "en-US");
                        setSaved(false);
                      }}
                    >
                      <option value="en-US">{LOCALE_LABELS["en-US"]}</option>
                      <option value="en-GB">{LOCALE_LABELS["en-GB"]}</option>
                    </SelectField>
                    <SelectField
                      label={settingsCopy.profile.timeZone}
                      value={timeZone}
                      disabled={pending}
                      hint={settingsCopy.profile.timeZoneHint}
                      onChange={(event) => {
                        setTimeZone(event.target.value);
                        setSaved(false);
                      }}
                    >
                      {timeZones.map((zone) => (
                        <option key={zone} value={zone}>
                          {zone}
                        </option>
                      ))}
                    </SelectField>
                  </div>

                  {error === undefined ? null : (
                    <Alert
                      tone="danger"
                      title={settingsCopy.profile.error}
                      action={
                        <Button
                          type="button"
                          variant="outline"
                          onClick={submitProfile}
                          disabled={!canSave}
                        >
                          {settingsCopy.profile.retry}
                        </Button>
                      }
                    >
                      {settingsCopy.profile.invalid}
                    </Alert>
                  )}
                  {saved ? (
                    <Alert tone="success" title={settingsCopy.profile.saved} />
                  ) : null}

                  <div className="flex flex-wrap items-center gap-3">
                    <Button
                      type="submit"
                      variant="primary"
                      loading={pending}
                      disabled={!canSave}
                    >
                      {pending ? settingsCopy.profile.saving : settingsCopy.profile.save}
                    </Button>
                    {online ? null : (
                      <span className="font-body text-caption text-text-secondary">
                        {settingsCopy.offline.body}
                      </span>
                    )}
                  </div>
                </form>
              </section>
            </Card>

            <div className="flex flex-col gap-6">
              <Card>
                <section aria-labelledby="controls-heading" className="flex flex-col gap-3">
                  <h2 id="controls-heading" className="font-display text-heading-2">
                    {settingsCopy.controls.heading}
                  </h2>
                  <Link
                    href="/settings/policy"
                    className="flex min-h-12 flex-col justify-center rounded-md border border-border px-3 py-2 transition-colors hover:bg-ink-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none"
                  >
                    <span className="font-body text-label font-medium text-text-primary">
                      {settingsCopy.controls.policy.title}
                    </span>
                    <span className="font-body text-caption text-text-secondary">
                      {settingsCopy.controls.policy.action}
                    </span>
                  </Link>
                  <Link
                    href="/settings/memory"
                    className="flex min-h-12 flex-col justify-center rounded-md border border-border px-3 py-2 transition-colors hover:bg-ink-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none"
                  >
                    <span className="font-body text-label font-medium text-text-primary">
                      {settingsCopy.controls.memory.title}
                    </span>
                    <span className="font-body text-caption text-text-secondary">
                      {settingsCopy.controls.memory.action}
                    </span>
                  </Link>
                  <Link
                    href="#privacy"
                    className="flex min-h-12 flex-col justify-center rounded-md border border-border px-3 py-2 transition-colors hover:bg-ink-200 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none"
                  >
                    <span className="font-body text-label font-medium text-text-primary">
                      {settingsCopy.controls.privacy.title}
                    </span>
                    <span className="font-body text-caption text-text-secondary">
                      {settingsCopy.controls.privacy.action}
                    </span>
                  </Link>
                </section>
              </Card>

              <Card id="privacy" className="scroll-mt-6">
                <section aria-labelledby="privacy-heading" className="flex flex-col gap-4">
                  <div>
                    <h2 id="privacy-heading" className="font-display text-heading-2">
                      {settingsCopy.privacy.heading}
                    </h2>
                    <p className="mt-1 font-body text-body text-text-secondary">
                      {settingsCopy.privacy.intro}
                    </p>
                  </div>

                  <div className="flex flex-col gap-1">
                    <label className="flex min-h-12 items-start gap-3 rounded-md px-1 py-2">
                      <input
                        type="checkbox"
                        checked={analytics}
                        className="mt-1 h-icon-sm w-icon-sm accent-dusk-700"
                        onChange={(event) => changeAnalytics(event.target.checked)}
                      />
                      <span className="flex flex-col gap-1">
                        <span className="font-body text-label font-medium text-text-primary">
                          {settingsCopy.privacy.analyticsLabel}
                        </span>
                        <span className="font-body text-caption text-text-secondary">
                          {settingsCopy.privacy.analyticsBody}
                        </span>
                      </span>
                    </label>
                    {analyticsSaved ? (
                      <p role="status" className="font-body text-caption text-sage-700">
                        {settingsCopy.privacy.analyticsSaved}
                      </p>
                    ) : null}
                  </div>

                  <div className="border-t border-border pt-4">
                    <p className="font-body text-caption text-text-secondary">
                      {settingsCopy.privacy.deleteBody}
                    </p>
                    <Button
                      type="button"
                      variant="outline"
                      className="mt-2 text-crimson-700"
                      disabled={!online}
                      onClick={() => {
                        setDeleteError(undefined);
                        setDeleteOpen(true);
                      }}
                    >
                      {settingsCopy.privacy.deleteLabel}
                    </Button>
                  </div>
                </section>
              </Card>
            </div>
          </div>
        </>
      )}

      <section
        aria-labelledby="sign-out-heading"
        className="flex flex-wrap items-center justify-between gap-4 border-t border-border pt-4"
      >
        <div>
          <h2 id="sign-out-heading" className="font-body text-label font-medium text-text-primary">
            {settingsCopy.signOut.label}
          </h2>
          <p className="font-body text-caption text-text-secondary">
            {settingsCopy.signOut.hint}
          </p>
        </div>
        <form action={signOutAction}>
          <Button type="submit" variant="secondary">
            {settingsCopy.signOut.label}
          </Button>
        </form>
      </section>

      {deleteOpen ? (
      <Dialog
        open={deleteOpen}
        className="m-auto"
        onClose={() => {
          if (!deletePending) setDeleteOpen(false);
        }}
        title={settingsCopy.privacy.deleteDialogTitle}
        footer={
          <>
            <Button
              type="button"
              variant="ghost"
              disabled={deletePending}
              onClick={() => setDeleteOpen(false)}
            >
              {settingsCopy.privacy.deleteCancel}
            </Button>
            <Button
              type="button"
              variant="destructive"
              loading={deletePending}
              onClick={confirmDelete}
            >
              {deletePending
                ? settingsCopy.privacy.deleting
                : settingsCopy.privacy.deleteConfirm}
            </Button>
          </>
        }
      >
        <p>{settingsCopy.privacy.deleteDialogBody}</p>
        {deleteError === undefined ? null : (
          <Alert tone="danger" title={deleteError} className="mt-3" />
        )}
      </Dialog>
      ) : null}
    </div>
  );
}
