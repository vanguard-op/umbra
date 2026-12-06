import type { ComponentProps } from "react";

import { cx } from "@/lib/cn";

import { Icon } from "./icon";
import { focusRing } from "./focus";

const SELECT_CLASSES =
  "h-input-height w-full appearance-none rounded-md border border-border bg-surface px-3 pr-8 text-body text-text-primary transition-colors duration-150 motion-reduce:transition-none focus:border-dusk-500 aria-invalid:border-crimson-500 aria-invalid:bg-crimson-100 aria-invalid:focus:border-crimson-500 disabled:border-ink-300 disabled:bg-surface-secondary disabled:text-ink-300";

export type SelectProps = ComponentProps<"select">;

/** Native select with the brand chevron; the options stay platform-native and keyboard-operable. */
export function Select({ className, children, ...rest }: SelectProps) {
  return (
    <div className="relative">
      <select className={cx(SELECT_CLASSES, focusRing, className)} {...rest}>
        {children}
      </select>
      <Icon
        name="chevron-down"
        size="sm"
        className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-text-secondary"
      />
    </div>
  );
}
