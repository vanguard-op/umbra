import type { ComponentProps } from "react";

import { cx } from "@/lib/cn";

import { focusRing } from "./focus";

const INPUT_CLASSES =
  "h-input-height w-full rounded-md border border-border bg-surface px-3 text-body text-text-primary placeholder:text-text-secondary transition-colors duration-150 motion-reduce:transition-none focus:border-dusk-500 aria-invalid:border-crimson-500 aria-invalid:bg-crimson-100 aria-invalid:focus:border-crimson-500 disabled:border-ink-300 disabled:bg-surface-secondary disabled:text-ink-300";

export type InputProps = ComponentProps<"input">;

/** Token-bound text control; pass `aria-invalid` through `Field` when the value is rejected. */
export function Input({ className, ...rest }: InputProps) {
  return <input className={cx(INPUT_CLASSES, focusRing, className)} {...rest} />;
}
