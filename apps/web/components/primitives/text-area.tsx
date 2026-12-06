import type { ComponentProps } from "react";

import { cx } from "@/lib/cn";

import { focusRing } from "./focus";

const TEXT_AREA_CLASSES =
  "w-full resize-y rounded-md border border-border bg-surface px-3 py-3 text-body text-text-primary placeholder:text-text-secondary transition-colors duration-150 motion-reduce:transition-none focus:border-dusk-500 aria-invalid:border-crimson-500 aria-invalid:bg-crimson-100 aria-invalid:focus:border-crimson-500 disabled:border-ink-300 disabled:bg-surface-secondary disabled:text-ink-300";

export type TextAreaProps = ComponentProps<"textarea">;

/** Multi-line control; height follows `rows` so the screen owns how much room the writing gets. */
export function TextArea({ className, rows = 4, ...rest }: TextAreaProps) {
  return <textarea rows={rows} className={cx(TEXT_AREA_CLASSES, focusRing, className)} {...rest} />;
}
