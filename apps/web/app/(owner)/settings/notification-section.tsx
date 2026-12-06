"use client";

import { useId, useState, type FormEvent } from "react";

import { Alert } from "@/components/primitives/alert";
import { Button, ButtonLink } from "@/components/primitives/button";
import { Field } from "@/components/primitives/field";
import { Input } from "@/components/primitives/input";
import { Select } from "@/components/primitives/select";

import type { NotificationChannel, NotificationInput } from "./notification-actions";
import { settingsCopy } from "./copy";
import { formatHour, isValidClock, quietWindow } from "./format";
import type { ActionResult } from "./types";
import type { components } from "../../../lib/api/schema";

type NotificationPreference = components["schemas"]["NotificationPreference"];

/** The defaults the screen shows before a preference exists (Screen 18 Empty). */
export const DEFAULT_DIGEST_HOUR = 9;
export const DEFAULT_CHANNELS: NotificationChannel = "push";

const CHANNELS: readonly NotificationChannel[] = ["push", "email", "both", "none"];
const HOURS: readonly number[] = Array.from({ length: 24 }, (_, hour) => hour);

export interface NotificationSectionProps {
  readonly preference: NotificationPreference | null;
  readonly timeZone: string;
  readonly locale: string;
  readonly online: boolean;
  readonly loadFailed?: boolean;
  readonly onSave: (input: NotificationInput) => Promise<ActionResult>;
  readonly retryHref?: string;
}

/**
 * Screen 18 notification choice: the digest hour, the delivery channels, and the quiet window.
 *
 * Quiet hours follow the same five states as a policy rule. A missing preference shows defaults and
 * the first save creates it; the section never writes until the owner submits (FEAT-012).
 */
export function NotificationSection({
  preference,
  timeZone,
  locale,
  online,
  loadFailed = false,
  onSave,
  retryHref = "/settings",
}: NotificationSectionProps) {
  const headingId = useId();
  const digestId = useId();
  const channelsId = useId();
  const startId = useId();
  const endId = useId();

  const [digestHour, setDigestHour] = useState(
    preference?.digestHour ?? DEFAULT_DIGEST_HOUR,
  );
  const [channels, setChannels] = useState<NotificationChannel>(
    preference?.channels ?? DEFAULT_CHANNELS,
  );
  const [quietStart, setQuietStart] = useState(preference?.quietStart ?? "");
  const [quietEnd, setQuietEnd] = useState(preference?.quietEnd ?? "");
  const [pending, setPending] = useState(false);
  const [saved, setSaved] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  const quiet = quietWindow(quietStart, quietEnd);
  const invalidQuiet = quiet.state === "invalid";
  const startInvalid =
    invalidQuiet && (quietStart.trim() === "" || !isValidClock(quietStart));
  const endInvalid =
    invalidQuiet && (quietEnd.trim() === "" || !isValidClock(quietEnd));
  const canSave = online && !pending && !invalidQuiet;

  function markDirty(): void {
    setSaved(false);
    setFailure(null);
  }

  async function submit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!canSave) return;

    const hasWindow = quiet.state === "overnight" || quiet.state === "daytime";
    setPending(true);
    setSaved(false);
    setFailure(null);
    const result = await onSave({
      digestHour,
      channels,
      quietStart: hasWindow ? quietStart : null,
      quietEnd: hasWindow ? quietEnd : null,
    });
    setPending(false);

    if (result.ok) {
      setSaved(true);
      return;
    }
    setFailure(
      result.code === "unauthenticated"
        ? settingsCopy.sessionEnded
        : result.code === "invalid"
          ? settingsCopy.notifications.invalidSummary
          : settingsCopy.notifications.error,
    );
  }

  const note =
    quiet.state === "not-set"
      ? settingsCopy.notifications.notSet
      : quiet.state === "equal"
        ? settingsCopy.notifications.equal
        : quiet.state === "overnight"
          ? settingsCopy.notifications.overnight
          : quiet.state === "daytime"
            ? settingsCopy.notifications.daytime
            : settingsCopy.notifications.invalid;

  return (
    <section aria-labelledby={headingId} className="flex flex-col gap-5 border-t border-border pt-6 desktop:border-t-0 desktop:pt-0">
      <div className="flex flex-col gap-1">
        <h2 id={headingId} className="font-display text-heading-1 text-text-primary">
          {settingsCopy.notifications.heading}
        </h2>
        <p className="text-body text-text-secondary">{settingsCopy.notifications.intro}</p>
      </div>

      {loadFailed ? (
        <Alert
          tone="error"
          title={settingsCopy.loadError.title}
          action={
            <ButtonLink href={retryHref} variant="outline">
              {settingsCopy.loadError.retry}
            </ButtonLink>
          }
        >
          {settingsCopy.loadError.body}
        </Alert>
      ) : (
        <form className="flex flex-col gap-5" onSubmit={submit} noValidate>
          {preference === null ? (
            <p className="text-caption text-text-secondary">{settingsCopy.notifications.empty}</p>
          ) : null}

          <div className="grid gap-5 phablet:grid-cols-2">
            <Field
              id={digestId}
              label={settingsCopy.notifications.digestLabel}
              hint={settingsCopy.notifications.digestHint(timeZone)}
            >
              {(control) => (
                <Select
                  {...control}
                  name="digestHour"
                  value={String(digestHour)}
                  disabled={pending}
                  onChange={(event) => {
                    setDigestHour(Number.parseInt(event.target.value, 10));
                    markDirty();
                  }}
                >
                  {HOURS.map((hour) => (
                    <option key={hour} value={String(hour)}>
                      {formatHour(hour, locale)}
                    </option>
                  ))}
                </Select>
              )}
            </Field>
          </div>

          <fieldset className="flex flex-col gap-3">
            <legend className="text-label text-text-primary">
              {settingsCopy.notifications.channelsLabel}
            </legend>
            <div className="grid gap-2 phablet:grid-cols-2">
              {CHANNELS.map((channel) => {
                const selected = channels === channel;
                return (
                  <label
                    key={channel}
                    className={
                      selected
                        ? "flex min-h-button-height cursor-pointer items-center gap-3 rounded-md border border-dusk-500 bg-dusk-100 px-4 py-3 text-label text-dusk-900"
                        : "flex min-h-button-height cursor-pointer items-center gap-3 rounded-md border border-border bg-surface px-4 py-3 text-label text-text-primary"
                    }
                  >
                    <input
                      type="radio"
                      name="channels"
                      value={channel}
                      checked={selected}
                      disabled={pending}
                      onChange={() => {
                        setChannels(channel);
                        markDirty();
                      }}
                      className="size-4 accent-dusk-700"
                      aria-describedby={channelsId}
                    />
                    {settingsCopy.notifications.channels[channel]}
                  </label>
                );
              })}
            </div>
            <p id={channelsId} className="text-caption text-text-secondary">
              {settingsCopy.notifications.channelsHint}
            </p>
          </fieldset>

          <div className="flex flex-col gap-3 border-t border-border pt-5">
            <div className="flex flex-col gap-1">
              <h3 className="font-display text-heading-2 text-text-primary">
                {settingsCopy.notifications.quietHeading}
              </h3>
              <p className="text-body text-text-secondary">
                {settingsCopy.notifications.quietIntro}
              </p>
            </div>

            <div className="grid gap-5 phablet:grid-cols-2">
              <Field
                id={startId}
                label={settingsCopy.notifications.quietStart}
                {...(startInvalid ? { error: settingsCopy.notifications.invalid } : {})}
              >
                {(control) => (
                  <Input
                    {...control}
                    name="quietStart"
                    type="time"
                    value={quietStart}
                    disabled={pending}
                    onChange={(event) => {
                      setQuietStart(event.target.value);
                      markDirty();
                    }}
                  />
                )}
              </Field>
              <Field
                id={endId}
                label={settingsCopy.notifications.quietEnd}
                {...(endInvalid ? { error: settingsCopy.notifications.invalid } : {})}
              >
                {(control) => (
                  <Input
                    {...control}
                    name="quietEnd"
                    type="time"
                    value={quietEnd}
                    disabled={pending}
                    onChange={(event) => {
                      setQuietEnd(event.target.value);
                      markDirty();
                    }}
                  />
                )}
              </Field>
            </div>
            <p className="text-caption text-text-secondary" aria-live="polite">
              {note}
            </p>
          </div>

          {saved ? <Alert tone="success">{settingsCopy.notifications.saved}</Alert> : null}

          {failure === null ? null : (
            <Alert
              tone="error"
              title={settingsCopy.notifications.error}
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
              {pending
                ? settingsCopy.notifications.saving
                : settingsCopy.notifications.save}
            </Button>
          </div>
        </form>
      )}
    </section>
  );
}
