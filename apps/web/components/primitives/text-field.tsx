"use client";

import { useId, type InputHTMLAttributes } from "react";

import { cx } from "../../lib/cn";

import styles from "./field.module.css";

export interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
  error?: string;
}

/**
 * Labelled text input. The label is always visible, the hint or error is wired through
 * `aria-describedby`, and an invalid field carries `aria-invalid` so colour is never the only cue
 * (WCAG 2.2 AA, NFR-030).
 */
export function TextField({
  id,
  label,
  hint,
  error,
  className,
  required,
  ...rest
}: TextFieldProps) {
  const generatedId = useId();
  const fieldId = id ?? generatedId;
  const messageId = `${fieldId}-message`;
  const message = error ?? hint;
  const messageTone = error === undefined ? "text-text-secondary" : "text-crimson-700";

  return (
    <div className={cx("flex flex-col gap-2", className)}>
      <label htmlFor={fieldId} className="font-body text-label font-medium text-text-primary">
        {label}
        {required === true ? (
          <span aria-hidden="true" className="text-crimson-700">
            {" "}
            *
          </span>
        ) : null}
      </label>
      <input
        {...rest}
        id={fieldId}
        required={required}
        aria-invalid={error === undefined ? undefined : true}
        aria-describedby={message === undefined ? undefined : messageId}
        className={cx(styles.control, "border border-solid")}
      />
      {message === undefined ? null : (
        <p id={messageId} className={cx("text-caption", messageTone)}>
          {message}
        </p>
      )}
    </div>
  );
}
