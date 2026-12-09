"use client";

/**
 * The four voice choices: preset, formality, reply length, and emoji use (FEAT-013, Screens 9, 18).
 *
 * One implementation serves the Settings voice section and a friend's voice sheet. Each group is a
 * fieldset of radio buttons, so the current value is announced by its label rather than by colour.
 */
import { useId } from "react";

import { focusRing } from "../../components/primitives/focus";
import { cx } from "../cn";

import { voiceOptionCopy } from "./copy";
import {
  VOICE_EMOJI_USES,
  VOICE_FORMALITIES,
  VOICE_REPLY_LENGTHS,
  VOICE_TONES,
  type VoiceSettings,
} from "./model";

interface VoiceChoiceProps<Value extends string> {
  readonly legend: string;
  readonly hint: string;
  readonly name: string;
  readonly value: Value;
  readonly options: readonly Value[];
  readonly labels: Readonly<Record<Value, { label: string; hint: string }>>;
  readonly disabled: boolean;
  readonly variant: VoiceControlsVariant;
  readonly onChange: (value: Value) => void;
}

function VoiceChoice<Value extends string>({
  legend,
  hint,
  name,
  value,
  options,
  labels,
  disabled,
  variant,
  onChange,
}: VoiceChoiceProps<Value>) {
  const hintId = useId();

  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="text-label text-text-primary">{legend}</legend>
      <p id={hintId} className="text-caption text-text-secondary">
        {hint}
      </p>
      {variant === "compact" ? (
        <div className="grid grid-cols-3 gap-2">
          {options.map((option) => {
            const selected = option === value;
            const labelId = `${hintId}-${option}-label`;
            const descriptionId = `${hintId}-${option}-hint`;
            return (
              <label
                key={option}
                className={cx(
                  "flex min-h-button-height cursor-pointer items-center justify-center gap-2 rounded-md border px-2 py-2 text-label transition-colors duration-150 motion-reduce:transition-none",
                  selected
                    ? "border-dusk-500 bg-dusk-100 text-dusk-900"
                    : "border-border bg-surface text-text-primary hover:bg-surface-secondary",
                  disabled && "cursor-not-allowed opacity-60",
                )}
              >
                <input
                  type="radio"
                  name={name}
                  value={option}
                  checked={selected}
                  disabled={disabled}
                  aria-labelledby={labelId}
                  aria-describedby={descriptionId}
                  onChange={() => onChange(option)}
                  className={cx("size-4 shrink-0 accent-dusk-700", focusRing)}
                />
                <span id={labelId}>{labels[option].label}</span>
                <span id={descriptionId} className="sr-only">
                  {labels[option].hint}
                </span>
              </label>
            );
          })}
        </div>
      ) : (
        <div className="flex flex-col gap-2">
          {options.map((option) => {
            const selected = option === value;
            const labelId = `${hintId}-${option}-label`;
            const descriptionId = `${hintId}-${option}-hint`;
            return (
              <label
                key={option}
                className={cx(
                  "flex min-h-button-height cursor-pointer items-start gap-3 rounded-md border px-3 py-2 transition-colors duration-150 motion-reduce:transition-none",
                  selected
                    ? "border-dusk-500 bg-dusk-100"
                    : "border-border bg-surface hover:bg-surface-secondary",
                  disabled && "cursor-not-allowed opacity-60",
                )}
              >
                <input
                  type="radio"
                  name={name}
                  value={option}
                  checked={selected}
                  disabled={disabled}
                  aria-labelledby={labelId}
                  aria-describedby={descriptionId}
                  onChange={() => onChange(option)}
                  className={cx("mt-1 size-4 shrink-0 accent-dusk-700", focusRing)}
                />
                <span className="flex min-w-0 flex-col gap-0.5">
                  <span id={labelId} className="text-label text-text-primary">
                    {labels[option].label}
                  </span>
                  <span id={descriptionId} className="text-caption text-text-secondary">
                    {labels[option].hint}
                  </span>
                </span>
              </label>
            );
          })}
        </div>
      )}
    </fieldset>
  );
}

/** Cards carry each value's meaning in place; compact chips fit a narrow sheet. */
export type VoiceControlsVariant = "cards" | "compact";

export interface VoiceControlsProps {
  readonly value: VoiceSettings;
  readonly onChange: (value: VoiceSettings) => void;
  readonly disabled?: boolean;
  /** Keeps each group's radio name unique when two editors could mount at once. */
  readonly groupPrefix: string;
  readonly variant?: VoiceControlsVariant;
}

export function VoiceControls({
  value,
  onChange,
  disabled = false,
  groupPrefix,
  variant = "cards",
}: VoiceControlsProps) {
  return (
    <div className={cx("grid gap-5", variant === "cards" && "phablet:grid-cols-2")}>
      <VoiceChoice
        legend={voiceOptionCopy.tone.legend}
        hint={voiceOptionCopy.tone.hint}
        name={`${groupPrefix}-tone`}
        value={value.tone}
        options={VOICE_TONES}
        labels={voiceOptionCopy.tone.options}
        disabled={disabled}
        variant={variant}
        onChange={(tone) => onChange({ ...value, tone })}
      />
      <VoiceChoice
        legend={voiceOptionCopy.formality.legend}
        hint={voiceOptionCopy.formality.hint}
        name={`${groupPrefix}-formality`}
        value={value.formality}
        options={VOICE_FORMALITIES}
        labels={voiceOptionCopy.formality.options}
        disabled={disabled}
        variant={variant}
        onChange={(formality) => onChange({ ...value, formality })}
      />
      <VoiceChoice
        legend={voiceOptionCopy.replyLength.legend}
        hint={voiceOptionCopy.replyLength.hint}
        name={`${groupPrefix}-reply-length`}
        value={value.replyLength}
        options={VOICE_REPLY_LENGTHS}
        labels={voiceOptionCopy.replyLength.options}
        disabled={disabled}
        variant={variant}
        onChange={(replyLength) => onChange({ ...value, replyLength })}
      />
      <VoiceChoice
        legend={voiceOptionCopy.emojiUse.legend}
        hint={voiceOptionCopy.emojiUse.hint}
        name={`${groupPrefix}-emoji-use`}
        value={value.emojiUse}
        options={VOICE_EMOJI_USES}
        labels={voiceOptionCopy.emojiUse.options}
        disabled={disabled}
        variant={variant}
        onChange={(emojiUse) => onChange({ ...value, emojiUse })}
      />
    </div>
  );
}
