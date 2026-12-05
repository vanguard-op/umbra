"use client";

import { useId } from "react";

import { cx } from "../../../lib/cn";

import { consentChoiceCopy, type ConsentChoice } from "./copy";

/** One-time consent is the default and the first option, as Screen 10 declares (R-003). */
const CHOICE_ORDER: readonly ConsentChoice[] = ["one_time", "persistent", "none"];

export interface ConsentChoiceFieldProps {
  value: ConsentChoice;
  onChange: (choice: ConsentChoice) => void;
  legend: string;
  disabled?: boolean;
}

/**
 * The consent scope picker shared by Screen 10 and the invite consent route.
 *
 * A fieldset of native radios: the browser moves through the group with the arrow keys, the checked
 * card carries the focus and selected tokens, and the label text — not colour alone — states each
 * scope.
 */
export function ConsentChoiceField({
  value,
  onChange,
  legend,
  disabled = false,
}: ConsentChoiceFieldProps) {
  const groupName = useId();

  return (
    <fieldset className="flex flex-col gap-2" disabled={disabled}>
      <legend className="mb-1 font-body text-label font-medium text-text-primary">
        {legend}
      </legend>
      {CHOICE_ORDER.map((choice) => {
        const selected = value === choice;
        const copy = consentChoiceCopy[choice];
        return (
          <label
            key={choice}
            className={cx(
              "flex cursor-pointer items-start gap-3 rounded-md border p-3 transition-colors motion-reduce:transition-none",
              selected
                ? "border-dusk-500 bg-dusk-100"
                : "border-border bg-surface hover:bg-ink-200",
              disabled ? "cursor-not-allowed opacity-60" : "",
            )}
          >
            <input
              type="radio"
              name={groupName}
              value={choice}
              checked={selected}
              onChange={() => onChange(choice)}
              className="mt-1 size-4 accent-dusk-700"
            />
            <span className="flex flex-col gap-1">
              <span className="font-body text-label font-medium text-text-primary">
                {copy.label}
              </span>
              <span className="font-body text-caption text-text-secondary">
                {copy.description}
              </span>
            </span>
          </label>
        );
      })}
    </fieldset>
  );
}
