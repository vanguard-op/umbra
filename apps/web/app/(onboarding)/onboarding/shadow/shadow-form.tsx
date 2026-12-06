"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";

import {
  Alert,
  Button,
  ButtonLink,
  Card,
  Field,
  Input,
  Skeleton,
} from "@/components/primitives";
import { focusRing } from "@/components/primitives/focus";
import { cx } from "@/lib/cn";

import { getOnboardingCopy } from "../../../(public)/onboarding-copy";
import { shadowCopy } from "./copy";
import nameCard from "./name-card.module.css";
import {
  previewShadow,
  saveShadow,
  type ShadowFailureCode,
  type ShadowTone,
} from "./actions";

export interface ShadowInitialValues {
  readonly name: string;
  readonly tone: ShadowTone;
}

export interface ShadowFormProps {
  readonly initial: ShadowInitialValues | null;
  readonly loadError: boolean;
  /** A safe internal route carried through onboarding for an invite or deep-link return. */
  readonly next?: string;
}

const MAX_NAME_LENGTH = 40;
const TONES: readonly ShadowTone[] = ["plain", "warm", "formal"];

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

/**
 * Screen 5: Shadow Introduction (FEAT-002, FEAT-013, Flow 1).
 *
 * The name card illustration points at the empty name field, the tone choice sits beside the
 * preview on a wide screen, and the preview always has a written fallback when the model cannot
 * answer. Continue stays disabled until the shadow has a name; a failed save keeps every choice.
 */
export function ShadowForm({ initial, loadError, next }: ShadowFormProps) {
  const copy = getOnboardingCopy();
  const router = useRouter();
  const online = useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
  const requestRef = useRef(0);

  const [name, setName] = useState(initial?.name ?? "");
  const [tone, setTone] = useState<ShadowTone>(initial?.tone ?? "plain");
  const [previewText, setPreviewText] = useState(copy.shadow.staticPreview[initial?.tone ?? "plain"]);
  const [previewGenerated, setPreviewGenerated] = useState(false);
  const [previewPending, setPreviewPending] = useState(true);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<ShadowFailureCode | null>(null);

  useEffect(() => {
    if (loadError) return;
    const requestId = requestRef.current + 1;
    requestRef.current = requestId;
    setPreviewPending(true);

    void previewShadow(tone)
      .then((outcome) => {
        if (requestRef.current !== requestId) return;
        if (outcome.ok && outcome.text.trim().length > 0) {
          setPreviewText(outcome.text);
          setPreviewGenerated(outcome.generated);
        } else {
          setPreviewText(copy.shadow.staticPreview[tone]);
          setPreviewGenerated(false);
        }
      })
      .catch(() => {
        if (requestRef.current !== requestId) return;
        setPreviewText(copy.shadow.staticPreview[tone]);
        setPreviewGenerated(false);
      })
      .finally(() => {
        if (requestRef.current !== requestId) return;
        setPreviewPending(false);
      });

    return () => {
      requestRef.current += 1;
    };
  }, [tone, copy.shadow.staticPreview, loadError]);

  const submit = async () => {
    const trimmed = name.trim();
    if (busy || !online || loadError || trimmed.length === 0) return;
    if (trimmed.length > MAX_NAME_LENGTH) return;

    setBusy(true);
    setFailure(null);
    const outcome = await saveShadow({ name: trimmed, tone });
    setBusy(false);

    if (outcome.ok) {
      router.push(next ?? outcome.destination);
      return;
    }
    setFailure(outcome.code);
  };

  const nameTooLong = name.length > MAX_NAME_LENGTH;
  const canSubmit =
    online && !busy && !loadError && !nameTooLong && name.trim().length > 0;
  const showPreviewSkeleton = previewPending || busy;

  if (loadError) {
    return (
      <section className="mx-auto flex w-full max-w-2xl flex-col gap-7 py-4 tablet:py-6">
        <div className="flex flex-col gap-3">
          <p className="text-caption text-text-secondary">{copy.shadow.stepCount}</p>
          <h1 className="text-display-2 text-text-primary">{copy.shadow.title}</h1>
        </div>
        <Alert
          tone="error"
          title={copy.shadow.loadErrorTitle}
          action={
            <Button variant="outline" onClick={() => router.refresh()}>
              {copy.common.retry}
            </Button>
          }
        >
          {copy.shadow.loadErrorBody}
        </Alert>
      </section>
    );
  }

  return (
    <section className="mx-auto flex w-full max-w-2xl flex-col gap-5 py-4 tablet:py-6 desktop:py-6">
      <div className="flex flex-col gap-3">
        <p className="text-caption text-text-secondary">{copy.shadow.stepCount}</p>
        <h1 className="text-display-2 text-text-primary">{copy.shadow.title}</h1>
        <p className="text-body-lg text-text-secondary">{copy.shadow.lede}</p>
      </div>

      <div className="grid gap-5 tablet:grid-cols-2 tablet:items-start">
        <div className="flex flex-col gap-5">
          <div className="w-full max-w-sm">
            <Image
              src="/name-card.svg"
              width={640}
              height={480}
              alt={copy.shadow.illustrationAlt}
              unoptimized
              loading="eager"
              className={cx("h-auto w-full", nameCard.light)}
            />
            <Image
              src="/name-card-dark.svg"
              width={640}
              height={480}
              alt={copy.shadow.illustrationAlt}
              unoptimized
              loading="eager"
              className={cx("h-auto w-full", nameCard.dark)}
            />
          </div>

          <Field
            id="shadow-name"
            label={copy.shadow.nameLabel}
            hint={copy.shadow.nameCount(name.length)}
            {...(nameTooLong ? { error: shadowCopy.nameTooLong } : {})}
          >
            {(control) => (
              <Input
                {...control}
                name="shadowName"
                autoComplete="off"
                placeholder={copy.shadow.namePlaceholder}
                value={name}
                disabled={busy}
                onChange={(event) => setName(event.target.value)}
              />
            )}
          </Field>
        </div>

        <div className="flex flex-col gap-5">
          <fieldset className="flex flex-col gap-3">
            <legend className="text-label text-text-primary">{copy.shadow.toneLabel}</legend>
            <div className="flex flex-col gap-2">
              {TONES.map((value) => {
                const option = copy.shadow.tones[value];
                const selected = tone === value;
                return (
                  <label
                    key={value}
                    className={cx(
                      "flex min-h-button-height cursor-pointer items-start gap-3 rounded-md border p-3 transition-colors duration-150 motion-reduce:transition-none",
                      selected
                        ? "border-dusk-500 bg-dusk-100"
                        : "border-border bg-surface hover:bg-surface-secondary",
                      focusRing,
                    )}
                  >
                    <input
                      type="radio"
                      name="shadow-tone"
                      value={value}
                      checked={selected}
                      disabled={busy}
                      onChange={() => setTone(value)}
                      className={cx("mt-1 size-4 shrink-0 accent-dusk-700", focusRing)}
                    />
                    <span className="flex flex-col gap-1">
                      <span className="text-label text-text-primary">{option.label}</span>
                      <span className="text-caption text-text-secondary">{option.hint}</span>
                    </span>
                  </label>
                );
              })}
            </div>
          </fieldset>

          <Card className="flex flex-col gap-3">
          <div
            className="flex flex-col gap-3"
            aria-busy={showPreviewSkeleton || undefined}
          >
            <p className="text-label text-text-secondary">{copy.shadow.previewLabel}</p>
            {showPreviewSkeleton ? (
              <div className="flex flex-col gap-3" role="status">
                <span className="sr-only">{copy.shadow.previewLoading}</span>
                <Skeleton shape="text" className="w-11/12" />
                <Skeleton shape="text" className="w-4/5" />
                <Skeleton shape="text" className="w-2/3" />
              </div>
            ) : (
              <>
                <p aria-live="polite" className="text-body-lg text-text-primary">
                  {previewText}
                </p>
                <p className="text-caption text-text-secondary">
                  {previewGenerated
                    ? copy.shadow.previewCaption(name)
                    : copy.shadow.previewStaticNote}
                </p>
              </>
            )}
          </div>
          </Card>
        </div>
      </div>

      {failure === null ? null : (
        <Alert
          tone="error"
          title={copy.shadow.saveErrorTitle}
          action={
            failure === "unauthenticated" ? (
              <ButtonLink href="/welcome" variant="outline">
                {copy.common.sessionExpired}
              </ButtonLink>
            ) : (
              <Button
                variant="outline"
                onClick={() => void submit()}
                disabled={busy || !online}
              >
                {copy.common.retry}
              </Button>
            )
          }
        >
          {failure === "network" ? copy.common.networkError : copy.shadow.saveErrorBody}
        </Alert>
      )}

      {online ? null : (
        <Alert tone="info" title={copy.welcome.offlineTitle}>
          {copy.welcome.offlineBody}
        </Alert>
      )}

      <Button
        type="button"
        isPending={busy}
        disabled={!canSubmit}
        onClick={() => void submit()}
        className="w-full tablet:w-auto"
      >
        {copy.shadow.continue}
      </Button>
    </section>
  );
}
