import type { ReactNode } from "react";

import { cx } from "@/lib/cn";

export interface FieldControlProps {
  readonly id: string;
  readonly "aria-describedby"?: string;
  readonly "aria-invalid"?: true;
}

export interface FieldProps {
  readonly id: string;
  readonly label: string;
  readonly hint?: string;
  readonly error?: string;
  /** The control receives its id and the accessibility wiring; the screen keeps its own props. */
  readonly children: (control: FieldControlProps) => ReactNode;
  readonly className?: string;
}

/**
 * Label, hint, and error share one id contract so a field never loses its description
 * (NFR-030: every input is labelled and every error is tied to its field).
 */
export function Field({ id, label, hint, error, children, className }: FieldProps) {
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const describedBy =
    [hint === undefined ? null : hintId, error === undefined ? null : errorId]
      .filter((value): value is string => value !== null)
      .join(" ") || undefined;

  return (
    <div className={cx("flex flex-col gap-2", className)}>
      <label htmlFor={id} className="text-label text-text-primary">
        {label}
      </label>
      {children({
        id,
        ...(describedBy === undefined ? {} : { "aria-describedby": describedBy }),
        ...(error === undefined ? {} : { "aria-invalid": true as const }),
      })}
      {hint === undefined ? null : (
        <p id={hintId} className="text-caption text-text-secondary">
          {hint}
        </p>
      )}
      {error === undefined ? null : (
        <p id={errorId} className="text-caption text-crimson-500" aria-live="polite">
          {error}
        </p>
      )}
    </div>
  );
}
