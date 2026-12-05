"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import {
  Alert,
  Button,
  SelectField,
  TextField,
} from "../../../../components/primitives";

import { getOnboardingCopy } from "../../../(public)/onboarding-copy";

import { saveProfile, type ProfileFailureCode } from "./actions";

export interface ProfileFormProps {
  initialDisplayName: string;
  initialLocale: "en-US" | "en-GB";
  initialTimeZone: string;
  /** The IANA identifiers the selector offers, with the default first. */
  timeZones: readonly string[];
  initialPhoto?: string;
  showPhoto?: boolean;
  locale?: string;
}

const MAX_PHOTO_BYTES = 5 * 1024 * 1024;
const ALLOWED_PHOTO_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

function initialsFor(name: string): string {
  const trimmed = name.trim();
  return trimmed.length === 0 ? "U" : trimmed.slice(0, 1).toUpperCase();
}

/**
 * Profile Setup (Screen 4, FEAT-001, EVT-004).
 *
 * The photo preview and the name field share the first view. A failed photo never discards the
 * entered name or locale: the action saves the text profile first, then returns the declared photo
 * error with retry and continue-without-photo paths. A name over 80 characters shows the declared
 * count and disables the primary action.
 */
export function ProfileForm({
  initialDisplayName,
  initialLocale,
  initialTimeZone,
  timeZones,
  initialPhoto,
  showPhoto = false,
  locale,
}: ProfileFormProps) {
  const copy = getOnboardingCopy(locale);
  const router = useRouter();
  const fileInput = useRef<HTMLInputElement>(null);

  const [displayName, setDisplayName] = useState(initialDisplayName);
  const [selectedLocale, setSelectedLocale] = useState(initialLocale);
  const [selectedTimeZone, setSelectedTimeZone] = useState(initialTimeZone);
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | undefined>(
    showPhoto ? initialPhoto : undefined,
  );
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [failure, setFailure] = useState<ProfileFailureCode | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (photo === null) return;
    const url = URL.createObjectURL(photo);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  const overLong = displayName.length > 80;
  const canContinue = displayName.trim().length > 0 && !overLong && !saving;

  const choosePhoto = (file: File | null) => {
    setFailure(null);
    setPhotoError(null);
    if (file === null) {
      setPhoto(null);
      setPreview(showPhoto ? initialPhoto : undefined);
      return;
    }
    if (file.size > MAX_PHOTO_BYTES) {
      setPhoto(null);
      setPreview(showPhoto ? initialPhoto : undefined);
      setPhotoError(copy.profile.photoSizeError);
      return;
    }
    if (file.type.length > 0 && !ALLOWED_PHOTO_TYPES.has(file.type)) {
      setPhoto(null);
      setPreview(showPhoto ? initialPhoto : undefined);
      setPhotoError(copy.profile.photoTypeError);
      return;
    }
    setPhoto(file);
  };

  const submit = async (includePhoto: boolean) => {
    setSaving(true);
    setFailure(null);
    try {
      const body = new FormData();
      body.set("displayName", displayName.trim());
      body.set("locale", selectedLocale);
      body.set("timeZone", selectedTimeZone);
      if (includePhoto && photo !== null) body.set("photo", photo);

      const outcome = await saveProfile(body);
      if (outcome.ok) {
        router.push(outcome.destination);
        router.refresh();
        return;
      }
      setFailure(outcome.code);
    } catch {
      setFailure("server");
    } finally {
      setSaving(false);
    }
  };

  const failureBody =
    failure === "photo"
      ? copy.profile.photoErrorBody
      : failure === "network"
        ? copy.common.networkError
        : failure === "rate_limited"
          ? copy.common.rateLimited
          : failure === "unauthenticated"
            ? copy.common.sessionExpired
            : copy.profile.saveErrorBody;

  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-6">
      <header className="flex flex-col gap-3">
        <h1 className="text-balance font-display text-display-2 text-text-primary">
          {copy.profile.title}
        </h1>
        <p className="text-pretty text-body text-text-secondary">{copy.profile.lede}</p>
      </header>

      {failure === "photo" ? (
        <Alert
          tone="danger"
          title={copy.profile.photoErrorTitle}
          action={
            <div className="flex flex-wrap gap-3">
              <Button
                variant="secondary"
                onClick={() => {
                  void submit(true);
                }}
                loading={saving}
                disabled={photo === null}
              >
                {copy.profile.retryPhoto}
              </Button>
              <Button
                variant="ghost"
                onClick={() => {
                  void submit(false);
                }}
                loading={saving}
              >
                {copy.profile.skipPhoto}
              </Button>
            </div>
          }
        >
          {failureBody}
        </Alert>
      ) : failure === null ? null : (
        <Alert
          tone="danger"
          title={copy.profile.saveErrorTitle}
          action={
            <Button
              variant="secondary"
              onClick={() => {
                void submit(photo !== null);
              }}
              loading={saving}
            >
              {copy.common.retry}
            </Button>
          }
        >
          {failureBody}
        </Alert>
      )}

      <form
        className="flex flex-col gap-6"
        onSubmit={(event) => {
          event.preventDefault();
          void submit(photo !== null);
        }}
      >
        <div className="flex flex-col gap-5 tablet:flex-row tablet:items-start tablet:gap-6">
          <div className="flex flex-col items-center gap-3 tablet:items-start">
            <div className="size-24 overflow-hidden rounded-full border border-border bg-dusk-100">
              {preview === undefined ? (
                <div
                  aria-hidden="true"
                  className="flex size-full items-center justify-center font-display text-display-2 text-dusk-700"
                >
                  {initialsFor(displayName)}
                </div>
              ) : (
                <img
                  src={preview}
                  alt={copy.profile.photoAlt}
                  className="size-full object-cover"
                />
              )}
            </div>
            <input
              ref={fileInput}
              id="profile-photo"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              tabIndex={-1}
              className="sr-only"
              aria-label={copy.profile.photoLabel}
              aria-hidden="true"
              disabled={saving}
              onChange={(event) => {
                choosePhoto(event.target.files?.[0] ?? null);
                event.target.value = "";
              }}
            />
            <Button
              variant="secondary"
              onClick={() => fileInput.current?.click()}
              disabled={saving}
            >
              {preview === undefined ? copy.profile.addPhoto : copy.profile.changePhoto}
            </Button>
            <p className="max-w-40 text-center text-caption text-text-secondary tablet:text-left">
              {copy.profile.photoHint}
            </p>
            {photoError === null ? null : (
              <p role="alert" className="text-center text-caption text-crimson-700 tablet:text-left">
                {photoError}
              </p>
            )}
          </div>

          <TextField
            className="flex-1"
            label={copy.profile.nameLabel}
            hint={
              overLong ? copy.profile.longName : copy.profile.nameCount(displayName.length)
            }
            error={overLong ? copy.profile.longNameCount(displayName.length) : undefined}
            type="text"
            name="displayName"
            autoComplete="name"
            value={displayName}
            disabled={saving}
            onChange={(event) => setDisplayName(event.target.value)}
            placeholder={copy.profile.namePlaceholder}
            required
          />
        </div>

        <SelectField
          label={copy.profile.localeLabel}
          value={selectedLocale}
          disabled={saving}
          onChange={(event) => {
            const value = event.target.value;
            if (value === "en-US" || value === "en-GB") setSelectedLocale(value);
          }}
        >
          <option value="en-US">{copy.profile.localeOptions.enUS}</option>
          <option value="en-GB">{copy.profile.localeOptions.enGB}</option>
        </SelectField>

        <SelectField
          label={copy.profile.timeZoneLabel}
          hint={copy.profile.timeZoneHint}
          name="timeZone"
          value={selectedTimeZone}
          disabled={saving}
          onChange={(event) => setSelectedTimeZone(event.target.value)}
        >
          {timeZones.map((zone) => (
            <option key={zone} value={zone}>
              {zone}
            </option>
          ))}
        </SelectField>

        <Button type="submit" loading={saving} disabled={!canContinue} fullWidth>
          {copy.profile.continue}
        </Button>
      </form>
    </div>
  );
}
