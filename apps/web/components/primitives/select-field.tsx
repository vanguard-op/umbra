"use client";

import { useId, type SelectHTMLAttributes } from "react";

import { cx } from "../../lib/cn";

import styles from "./field.module.css";

export interface SelectFieldProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  hint?: string;
  error?: string;
}

/** Native select styled with the same input tokens, so the platform picker stays available. */
export function SelectField({
  id,
  label,
  hint,
  error,
  className,
  required,
  children,
  ...rest
}: SelectFieldProps) {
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
      <select
        {...rest}
        id={fieldId}
        required={required}
        aria-invalid={error === undefined ? undefined : true}
        aria-describedby={message === undefined ? undefined : messageId}
        className={cx(styles.control, "border border-solid")}
      >
        {children}
      </select>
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
