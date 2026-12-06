"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";

import {
  Alert,
  Button,
  ButtonLink,
  Field,
  Icon,
  Input,
  Select,
} from "@/components/primitives";
import { cx } from "@/lib/cn";

import { getOnboardingCopy } from "../../../(public)/onboarding-copy";
import { saveProfile, type ProfileFailureCode } from "./actions";
import { DEFAULT_TIME_ZONE } from "./time-zones";

export interface ProfileInitialValues {
  readonly displayName: string;
  readonly locale: "en-US" | "en-GB";
  readonly timeZone: string;
}

export interface ProfileFormProps {
  readonly initial: ProfileInitialValues | null;
  readonly timeZones: readonly string[];
  readonly loadError: boolean;
  /** A safe internal route carried through onboarding for an invite or deep-link return. */
  readonly next?: string;
}

const ALLOWED_PHOTO_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const MAX_PHOTO_BYTES = 5 * 1024 * 1024;
const MAX_NAME_LENGTH = 80;

function subscribe(onChange: () => void): () => void {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

const onlineSnapshot = (): boolean => navigator.onLine;
const serverSnapshot = (): boolean => true;

function nextStep(destination: string, next: string | undefined): string {
  if (next === undefined) return destination;
  return `${destination}?next=${encodeURIComponent(next)}`;
}

/**
 * Screen 4: Profile Setup (FEAT-001, NFR-038).
 *
 * The name field and the photo preview own the screen; locale and time zone sit below them as a
 * quieter pair. A new profile starts on the device's IANA zone when the account still holds the
 * default UTC, and a photo failure never discards the text the owner already entered.
 */
export function ProfileForm({ initial, timeZones, loadError, next }: ProfileFormProps) {
  const copy = getOnboardingCopy();
  const router = useRouter();
  const online = useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
  const formRef = useRef<HTMLFormElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const [displayName, setDisplayName] = useState(initial?.displayName ?? "");
  const [locale, setLocale] = useState<"en-US" | "en-GB">(initial?.locale ?? "en-US");
  const [timeZone, setTimeZone] = useState(initial?.timeZone ?? DEFAULT_TIME_ZONE);
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<ProfileFailureCode | null>(null);
  const [photoSavedWithout, setPhotoSavedWithout] = useState(false);

  useEffect(() => {
    if (loadError || initial === null) return;
    if (initial.timeZone !== DEFAULT_TIME_ZONE) return;
    try {
      const detected = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (detected.length > 0 && timeZones.includes(detected)) setTimeZone(detected);
    } catch {
      // A runtime without an IANA database keeps the contract's UTC default.
    }
  }, [initial, loadError, timeZones]);

  useEffect(() => {
    if (photo === null) {
      setPreview(null);
      return;
    }
    const url = URL.createObjectURL(photo);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  const choosePhoto = (file: File | null) => {
    setPhotoSavedWithout(false);
    setFailure(null);
    if (file === null) {
      setPhoto(null);
      setPhotoError(null);
      return;
    }
    if (!ALLOWED_PHOTO_TYPES.has(file.type)) {
      setPhoto(null);
      setPhotoError(copy.profile.photoTypeError);
      return;
    }
    if (file.size > MAX_PHOTO_BYTES) {
      setPhoto(null);
      setPhotoError(copy.profile.photoSizeError);
      return;
    }
    setPhotoError(null);
    setPhoto(file);
  };

  const submit = async () => {
    if (busy || !online || loadError) return;
    const trimmedName = displayName.trim();
    if (trimmedName.length === 0 || trimmedName.length > MAX_NAME_LENGTH) return;

    const form = formRef.current;
    if (form === null) return;
    const data = new FormData(form);
    data.set("displayName", trimmedName);
    data.set("locale", locale);
    data.set("timeZone", timeZone);
    if (photo !== null) data.set("photo", photo);

    setBusy(true);
    setFailure(null);
    setPhotoSavedWithout(false);
    const outcome = await saveProfile(data);
    setBusy(false);

    if (outcome.ok) {
      router.push(nextStep("/onboarding/shadow", next));
      return;
    }
    if (outcome.code === "photo" && outcome.profileSaved === true) {
      setPhotoSavedWithout(true);
      setFailure("photo");
      return;
    }
    setFailure(outcome.code);
  };

  const nameTooLong = displayName.length > MAX_NAME_LENGTH;
  const canSubmit =
    online && !busy && !loadError && !nameTooLong && displayName.trim().length > 0;
  const photoDescribedBy =
    photoError === null ? "profile-photo-hint" : "profile-photo-hint profile-photo-error";

  if (loadError) {
    return (
      <section className="mx-auto flex w-full max-w-xl flex-col gap-7 py-4 tablet:py-6">
        <div className="flex flex-col gap-3">
          <p className="text-caption text-text-secondary">{copy.profile.stepCount}</p>
          <h1 className="text-display-2 text-text-primary">{copy.profile.title}</h1>
        </div>
        <Alert
          tone="error"
          title={copy.profile.loadErrorTitle}
          action={
            <Button variant="outline" onClick={() => router.refresh()}>
              {copy.common.retry}
            </Button>
          }
        >
          {copy.profile.loadErrorBody}
        </Alert>
      </section>
    );
  }

  return (
    <section className="mx-auto flex w-full max-w-xl flex-col gap-7 py-4 tablet:py-6 desktop:py-8">
      <div className="flex flex-col gap-3">
        <p className="text-caption text-text-secondary">{copy.profile.stepCount}</p>
        <h1 className="text-display-2 text-text-primary">{copy.profile.title}</h1>
        <p className="text-body-lg text-text-secondary">{copy.profile.lede}</p>
      </div>

      <form
        ref={formRef}
        noValidate
        className="flex flex-col gap-6"
        onSubmit={(event) => {
          event.preventDefault();
          void submit();
        }}
      >
        <div className="flex flex-col gap-5 tablet:flex-row tablet:items-start">
          <div className="flex shrink-0 flex-col items-start gap-2">
            <div
              className={cx(
                "flex size-8 items-center justify-center overflow-hidden rounded-full border border-border bg-surface-secondary",
                photoError === null ? null : "border-crimson-500",
              )}
            >
              {preview === null ? (
                <Icon name="friends" size="lg" className="text-text-secondary" />
              ) : (
                // The preview is a local object URL; it never leaves the browser.
                <img
                  src={preview}
                  alt={copy.profile.photoAlt}
                  className="size-full object-cover"
                />
              )}
            </div>
            <input
              ref={fileRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="sr-only"
              tabIndex={-1}
              aria-hidden="true"
              onChange={(event) => {
                choosePhoto(event.target.files?.[0] ?? null);
                event.target.value = "";
              }}
            />
            <Button
              type="button"
              variant="secondary"
              onClick={() => fileRef.current?.click()}
              disabled={busy}
              aria-describedby={photoDescribedBy}
            >
              {preview === null ? copy.profile.addPhoto : copy.profile.changePhoto}
            </Button>
            <p id="profile-photo-hint" className="text-caption text-text-secondary">
              {copy.profile.photoHint}
            </p>
            {photoError === null ? null : (
              <p id="profile-photo-error" role="alert" className="text-caption text-crimson-500">
                {photoError}
              </p>
            )}
          </div>

          <Field
            id="profile-name"
            label={copy.profile.nameLabel}
            hint={copy.profile.nameCount(displayName.length)}
            {...(nameTooLong ? { error: copy.profile.longName } : {})}
            className="flex-1"
          >
            {(control) => (
              <Input
                {...control}
                name="displayName"
                autoComplete="name"
                placeholder={copy.profile.namePlaceholder}
                value={displayName}
                disabled={busy}
                onChange={(event) => setDisplayName(event.target.value)}
              />
            )}
          </Field>
        </div>

        <div className="grid gap-5 tablet:grid-cols-2">
          <Field id="profile-locale" label={copy.profile.localeLabel}>
            {(control) => (
              <Select
                {...control}
                name="locale"
                value={locale}
                disabled={busy}
                onChange={(event) =>
                  setLocale(event.target.value === "en-GB" ? "en-GB" : "en-US")
                }
              >
                <option value="en-US">{copy.profile.localeOptions.enUS}</option>
                <option value="en-GB">{copy.profile.localeOptions.enGB}</option>
              </Select>
            )}
          </Field>

          <Field
            id="profile-time-zone"
            label={copy.profile.timeZoneLabel}
            hint={copy.profile.timeZoneHint}
          >
            {(control) => (
              <Select
                {...control}
                name="timeZone"
                value={timeZone}
                disabled={busy}
                onChange={(event) => setTimeZone(event.target.value)}
              >
                {timeZones.map((zone) => (
                  <option key={zone} value={zone}>
                    {zone}
                  </option>
                ))}
              </Select>
            )}
          </Field>
        </div>

        {photoSavedWithout ? (
          <Alert
            tone="warning"
            title={copy.profile.photoErrorTitle}
            action={
              <>
                <Button
                  variant="outline"
                  onClick={() => formRef.current?.requestSubmit()}
                  disabled={busy || !online}
                >
                  {copy.profile.retryPhoto}
                </Button>
                <Button
                  variant="ghost"
                  onClick={() => router.push(nextStep("/onboarding/shadow", next))}
                >
                  {copy.profile.skipPhoto}
                </Button>
              </>
            }
          >
            {copy.profile.photoErrorBody}
          </Alert>
        ) : null}

        {failure !== null && !(failure === "photo" && photoSavedWithout) ? (
          <Alert
            tone="error"
            title={
              failure === "photo" ? copy.profile.photoErrorTitle : copy.profile.saveErrorTitle
            }
            action={
              failure === "unauthenticated" ? (
                <ButtonLink href="/welcome" variant="outline">
                  {copy.common.sessionExpired}
                </ButtonLink>
              ) : (
                <Button
                  variant="outline"
                  onClick={() => formRef.current?.requestSubmit()}
                  disabled={busy || !online}
                >
                  {failure === "photo" ? copy.profile.retryPhoto : copy.common.retry}
                </Button>
              )
            }
          >
            {failure === "network"
              ? copy.common.networkError
              : failure === "photo"
                ? copy.profile.photoErrorBody
                : copy.profile.saveErrorBody}
          </Alert>
        ) : null}

        {online ? null : (
          <Alert tone="info" title={copy.welcome.offlineTitle}>
            {copy.welcome.offlineBody}
          </Alert>
        )}

        <Button
          type="submit"
          isPending={busy}
          disabled={!canSubmit}
          className="w-full tablet:w-auto"
        >
          {copy.profile.continue}
        </Button>
      </form>
    </section>
  );
}
