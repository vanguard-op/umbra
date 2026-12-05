"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Alert, Button, Card, SkeletonText, TextField } from "../../../../components/primitives";
import { cx } from "../../../../lib/cn";

import { getOnboardingCopy } from "../../../(public)/onboarding-copy";

import { previewShadow, saveShadow, type ShadowFailureCode, type ShadowTone } from "./actions";

export interface ShadowFormProps {
  initialName: string;
  initialTone: ShadowTone;
  illustrationSrc: string;
  locale?: string;
}

type PreviewState =
  | { kind: "loading" }
  | { kind: "generated"; text: string }
  | { kind: "static"; text: string };

const TONES: readonly ShadowTone[] = ["plain", "warm", "formal"];

/**
 * Shadow Introduction (Screen 5, FEAT-002/013 creation slice).
 *
 * The preview sits beside the tone choice: a tone change requests a new sample and the preview
 * skeleton holds its shape until the reply arrives. A model outage swaps in the declared written
 * sample with a note that it was not generated; it never blocks the tone choice or the save.
 */
export function ShadowForm({
  initialName,
  initialTone,
  illustrationSrc,
  locale,
}: ShadowFormProps) {
  const copy = getOnboardingCopy(locale);
  const router = useRouter();

  const [name, setName] = useState(initialName);
  const [tone, setTone] = useState<ShadowTone>(initialTone);
  const [preview, setPreview] = useState<PreviewState>({ kind: "loading" });
  const [saving, setSaving] = useState(false);
  const [failure, setFailure] = useState<ShadowFailureCode | null>(null);

  useEffect(() => {
    let active = true;
    setPreview({ kind: "loading" });

    void previewShadow(tone)
      .then((outcome) => {
        if (!active) return;
        if (outcome.ok && outcome.generated && outcome.text.trim().length > 0) {
          setPreview({ kind: "generated", text: outcome.text });
          return;
        }
        setPreview({ kind: "static", text: copy.shadow.staticPreview[tone] });
      })
      .catch(() => {
        if (active) setPreview({ kind: "static", text: copy.shadow.staticPreview[tone] });
      });

    return () => {
      active = false;
    };
  }, [tone, copy.shadow.staticPreview]);

  const canContinue = name.trim().length > 0 && name.length <= 40 && !saving;

  const submit = async () => {
    if (!canContinue) return;
    setSaving(true);
    setFailure(null);
    try {
      const outcome = await saveShadow({ name, tone });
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
    failure === "network"
      ? copy.common.networkError
      : failure === "rate_limited"
        ? copy.common.rateLimited
        : failure === "unauthenticated"
          ? copy.common.sessionExpired
          : copy.shadow.saveErrorBody;

  return (
    <div className="mx-auto flex w-full max-w-5xl flex-col gap-6 tablet:max-w-2xl desktop:max-w-5xl">
      <header className="flex flex-col gap-3">
        <h1 className="text-balance font-display text-display-2 text-text-primary">
          {copy.shadow.title}
        </h1>
        <p className="text-pretty text-body text-text-secondary">{copy.shadow.lede}</p>
      </header>

      {failure === null ? null : (
        <Alert
          tone="danger"
          title={copy.shadow.saveErrorTitle}
          action={
            <Button
              variant="secondary"
              onClick={() => {
                void submit();
              }}
              loading={saving}
              disabled={!canContinue}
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
          void submit();
        }}
      >
        <div className="grid gap-6 desktop:grid-cols-3 desktop:items-start">
          <div className="flex flex-col gap-5 desktop:col-span-2">
            <Image
              src={illustrationSrc}
              alt={copy.shadow.illustrationAlt}
              width={800}
              height={600}
              className="mx-auto h-auto w-full max-w-56 rounded-md desktop:mx-0"
            />

            <TextField
              label={copy.shadow.nameLabel}
              hint={copy.shadow.nameCount(name.length)}
              type="text"
              name="shadowName"
              autoComplete="off"
              maxLength={40}
              value={name}
              disabled={saving}
              onChange={(event) => setName(event.target.value)}
              placeholder={copy.shadow.namePlaceholder}
              required
            />

            <fieldset className="flex flex-col gap-2">
              <legend className="font-body text-label font-medium text-text-primary">
                {copy.shadow.toneLabel}
              </legend>
              <div className="grid grid-cols-3 gap-2">
                {TONES.map((option) => {
                  const selected = tone === option;
                  return (
                    <label
                      key={option}
                      className={cx(
                        "flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-md border px-2 py-2 transition-colors motion-reduce:transition-none has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-dusk-500",
                        selected
                          ? "border-dusk-700 bg-dusk-100 text-dusk-900"
                          : "border-border bg-surface text-text-primary hover:bg-surface-secondary",
                        saving && "cursor-not-allowed opacity-60",
                      )}
                    >
                      <input
                        type="radio"
                        name="tone"
                        value={option}
                        checked={selected}
                        disabled={saving}
                        onChange={() => setTone(option)}
                        className="sr-only"
                      />
                      <span
                        aria-hidden="true"
                        className={cx(
                          "size-2 shrink-0 rounded-full",
                          selected ? "bg-dusk-700" : "bg-border",
                        )}
                      />
                      <span className="font-body text-label font-medium">
                        {copy.shadow.tones[option].label}
                      </span>
                    </label>
                  );
                })}
              </div>
              <p className="text-caption text-text-secondary">{copy.shadow.tones[tone].hint}</p>
            </fieldset>
          </div>

          <div className="flex flex-col gap-4 desktop:col-span-1 desktop:self-end">
            <Card className="flex flex-col gap-3" aria-live="polite">
              <div className="flex items-baseline justify-between gap-3">
                <h2 className="font-display text-heading-2 text-text-primary">
                  {copy.shadow.previewLabel}
                </h2>
                <span className="font-mono text-caption text-text-secondary">
                  {copy.shadow.tones[tone].label}
                </span>
              </div>

              {preview.kind === "loading" ? (
                <div className="flex flex-col gap-2">
                  <span className="sr-only">{copy.shadow.previewLoading}</span>
                  <SkeletonText lines={3} />
                </div>
              ) : (
                <p className="text-pretty font-body text-body-lg text-text-primary">
                  {preview.text}
                </p>
              )}

              <p className="text-caption text-text-secondary">
                {copy.shadow.previewCaption(name)}
              </p>
              {preview.kind === "static" ? (
                <p className="text-caption text-text-secondary">
                  {copy.shadow.previewStaticNote}
                </p>
              ) : null}
            </Card>
          </div>
        </div>

        <div className="desktop:max-w-sm">
          <Button type="submit" loading={saving} disabled={!canContinue} fullWidth>
            {copy.shadow.continue}
          </Button>
        </div>
      </form>
    </div>
  );
}
