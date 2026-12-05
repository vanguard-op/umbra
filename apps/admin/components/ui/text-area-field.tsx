"use client";

import { useId, type TextareaHTMLAttributes } from "react";

import { cx } from "../../lib/cn";

import styles from "./field.module.css";

export interface TextAreaFieldProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string;
  hint?: string;
  error?: string;
}

/** Multi-line reason field; the reason is required before a privileged action confirms. */
export function TextAreaField({
  id,
  label,
  hint,
  error,
  className,
  required,
  rows = 3,
  ...rest
}: TextAreaFieldProps) {
  const generatedId = useId();
  const fieldId = id ?? generatedId;
  const messageId = `${fieldId}-message`;
  const message = error ?? hint;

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
      <textarea
        {...rest}
        id={fieldId}
        rows={rows}
        required={required}
        aria-invalid={error === undefined ? undefined : true}
        aria-describedby={message === undefined ? undefined : messageId}
        className={cx(styles.control, styles.textarea, "border border-solid")}
      />
      {message === undefined ? null : (
        <p
          id={messageId}
          className={cx("text-caption", error === undefined ? "text-text-secondary" : "text-crimson-700")}
        >
          {message}
        </p>
      )}
    </div>
  );
}
