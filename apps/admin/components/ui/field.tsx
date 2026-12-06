import type {
  InputHTMLAttributes,
  ReactNode,
  Ref,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from "react";

import { cx } from "../../lib/cn";

const CONTROL =
  "w-full rounded-md border border-border bg-surface px-3 text-body text-text-primary placeholder:text-text-secondary focus-visible:border-dusk-500 aria-[invalid=true]:border-crimson-500 aria-[invalid=true]:bg-crimson-100 disabled:cursor-not-allowed disabled:border-ink-300 disabled:bg-ink-200 disabled:text-ink-300";

interface FrameProps {
  id: string;
  label: string;
  hint?: string | undefined;
  error?: string | undefined;
  className?: string | undefined;
  children: ReactNode;
}

function FieldFrame({ id, label, hint, error, className, children }: FrameProps) {
  return (
    <div className={cx("flex flex-col gap-2", className)}>
      <label htmlFor={id} className="text-label text-text-primary">
        {label}
      </label>
      {children}
      {hint !== undefined && error === undefined ? (
        <p id={`${id}-hint`} className="text-caption text-text-secondary">
          {hint}
        </p>
      ) : null}
      {error !== undefined ? (
        <p id={`${id}-error`} className="text-caption text-crimson-700">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export interface TextFieldProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, "id"> {
  id: string;
  label: string;
  hint?: string;
  error?: string;
  inputRef?: Ref<HTMLInputElement>;
}

export function TextField({
  id,
  label,
  hint,
  error,
  className,
  inputRef,
  ...props
}: TextFieldProps) {
  return (
    <FieldFrame id={id} label={label} hint={hint} error={error} className={className}>
      <input
        ref={inputRef}
        id={id}
        className={cx(CONTROL, "h-input-height")}
        aria-invalid={error === undefined ? undefined : true}
        aria-describedby={
          error === undefined ? (hint === undefined ? undefined : `${id}-hint`) : `${id}-error`
        }
        {...props}
      />
    </FieldFrame>
  );
}

export interface SelectOption {
  value: string;
  label: string;
}

export interface SelectFieldProps
  extends Omit<SelectHTMLAttributes<HTMLSelectElement>, "id"> {
  id: string;
  label: string;
  hint?: string;
  error?: string;
  options: ReadonlyArray<SelectOption>;
}

export function SelectField({
  id,
  label,
  hint,
  error,
  options,
  className,
  ...props
}: SelectFieldProps) {
  return (
    <FieldFrame id={id} label={label} hint={hint} error={error} className={className}>
      <select
        id={id}
        className={cx(CONTROL, "h-input-height")}
        aria-invalid={error === undefined ? undefined : true}
        {...props}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </FieldFrame>
  );
}

export interface TextAreaFieldProps
  extends Omit<TextareaHTMLAttributes<HTMLTextAreaElement>, "id"> {
  id: string;
  label: string;
  hint?: string;
  error?: string;
}

export function TextAreaField({
  id,
  label,
  hint,
  error,
  className,
  rows = 4,
  ...props
}: TextAreaFieldProps) {
  return (
    <FieldFrame id={id} label={label} hint={hint} error={error} className={className}>
      <textarea
        id={id}
        rows={rows}
        className={cx(CONTROL, "py-3")}
        aria-invalid={error === undefined ? undefined : true}
        aria-describedby={
          error === undefined ? (hint === undefined ? undefined : `${id}-hint`) : `${id}-error`
        }
        {...props}
      />
    </FieldFrame>
  );
}
