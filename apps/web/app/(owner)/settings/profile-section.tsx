"use client";

import { useId, useMemo, useState, type FormEvent } from "react";

import { Alert } from "@/components/primitives/alert";
import { Button } from "@/components/primitives/button";
import { Field } from "@/components/primitives/field";
import { Input } from "@/components/primitives/input";
import { Select } from "@/components/primitives/select";

import type { ProfileInput } from "./account-actions";
import { settingsCopy } from "./copy";
import { supportedTimeZones } from "./format";
import type { ActionResult } from "./types";
import type { components } from "../../../lib/api/schema";

type UserView = components["schemas"]["UserView"];
type Locale = UserView["locale"];

export interface ProfileSectionProps {
  readonly user: UserView;
  readonly online: boolean;
  readonly onSave: (input: ProfileInput) => Promise<ActionResult>;
}

const LOCALES: readonly Locale[] = ["en-US", "en-GB"];

const MAX_NAME_LENGTH = 80;

function zoneOptionLabel(zone: string): string {
  return zone === "Etc/UTC" ? "UTC" : zone.replaceAll("_", " ");
}

/**
 * Screen 18 profile block: the owner's name, language, and time zone.
 *
 * The name and the two selects are the only writable fields; email stays server-owned. The client
 * checks the same rules as the action so Save disables before a round trip, but the action always
 * revalidates (NFR-019).
 */
export function ProfileSection({ user, online, onSave }: ProfileSectionProps) {
  const headingId = useId();
  const nameId = useId();
  const localeId = useId();
  const zoneId = useId();

  const [displayName, setDisplayName] = useState(user.displayName);
  const [locale, setLocale] = useState<Locale>(user.locale);
  const [timeZone, setTimeZone] = useState(user.timeZone);
  const [pending, setPending] = useState(false);
  const [saved, setSaved] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  const zones = useMemo(() => supportedTimeZones(user.timeZone), [user.timeZone]);
  const trimmedName = displayName.trim();
  const nameError =
    trimmedName.length === 0
      ? settingsCopy.profile.displayNameError
      : trimmedName.length > MAX_NAME_LENGTH
        ? settingsCopy.profile.displayNameError
        : undefined;
  const canSave = online && !pending && nameError === undefined;

  function markDirty(): void {
    setSaved(false);
    setFailure(null);
  }

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!canSave) return;

    setPending(true);
    setSaved(false);
    setFailure(null);
    const result = await onSave({ displayName: trimmedName, locale, timeZone });
    setPending(false);

    if (result.ok) {
      setSaved(true);
      return;
    }
    setFailure(
      result.code === "unauthenticated"
        ? settingsCopy.sessionEnded
        : settingsCopy.profile.error,
    );
  }

  return (
    <section
      aria-labelledby={headingId}
      className="flex flex-col gap-5 border-t border-border pt-6 first:border-t-0 first:pt-0"
    >
      <div className="flex flex-col gap-1">
        <h2 id={headingId} className="font-display text-heading-1 text-text-primary">
          {settingsCopy.profile.heading}
        </h2>
        <p className="text-body text-text-secondary">{settingsCopy.profile.intro}</p>
      </div>

      <form className="flex flex-col gap-5" onSubmit={submit} noValidate>
        <Field
          id={nameId}
          label={settingsCopy.profile.displayName}
          hint={settingsCopy.profile.displayNameHint}
          {...(nameError === undefined ? {} : { error: nameError })}
        >
          {(control) => (
            <Input
              {...control}
              name="displayName"
              autoComplete="name"
              value={displayName}
              maxLength={MAX_NAME_LENGTH}
              disabled={pending || !online}
              onChange={(event) => {
                setDisplayName(event.target.value);
                markDirty();
              }}
            />
          )}
        </Field>

        <div className="flex flex-col gap-1">
          <span className="text-label text-text-primary">{settingsCopy.profile.email}</span>
          <span className="text-body break-words text-text-primary">{user.email}</span>
          <span className="text-caption text-text-secondary">
            {settingsCopy.profile.emailHint}
          </span>
        </div>

        <div className="grid gap-5 phablet:grid-cols-2">
          <Field id={localeId} label={settingsCopy.profile.locale}>
            {(control) => (
              <Select
                {...control}
                name="locale"
                value={locale}
                disabled={pending || !online}
                onChange={(event) => {
                  const next = event.target.value;
                  if (next === "en-US" || next === "en-GB") {
                    setLocale(next);
                    markDirty();
                  }
                }}
              >
                {LOCALES.map((option) => (
                  <option key={option} value={option}>
                    {settingsCopy.profile.localeNames[option]}
                  </option>
                ))}
              </Select>
            )}
          </Field>

          <Field
            id={zoneId}
            label={settingsCopy.profile.timeZone}
            hint={settingsCopy.profile.timeZoneHint}
          >
            {(control) => (
              <Select
                {...control}
                name="timeZone"
                value={timeZone}
                disabled={pending || !online}
                onChange={(event) => {
                  setTimeZone(event.target.value);
                  markDirty();
                }}
              >
                {zones.map((zone) => (
                  <option key={zone} value={zone}>
                    {zoneOptionLabel(zone)}
                  </option>
                ))}
              </Select>
            )}
          </Field>
        </div>

        {saved ? (
          <Alert tone="success">{settingsCopy.profile.saved}</Alert>
        ) : null}

        {failure === null ? null : (
          <Alert
            tone="error"
            title={settingsCopy.profile.error}
            action={
              <Button variant="outline" type="submit" disabled={!canSave}>
                {settingsCopy.profile.retry}
              </Button>
            }
          >
            {failure}
          </Alert>
        )}

        {online ? null : (
          <p className="text-caption text-text-secondary">{settingsCopy.offline.body}</p>
        )}

        <div>
          <Button type="submit" isPending={pending} disabled={!canSave}>
            {pending ? settingsCopy.profile.saving : settingsCopy.profile.save}
          </Button>
        </div>
      </form>
    </section>
  );
}
