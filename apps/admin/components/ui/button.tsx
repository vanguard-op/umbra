import type {
  AnchorHTMLAttributes,
  ButtonHTMLAttributes,
  ReactNode,
} from "react";

import { cx } from "../../lib/cn";

export type ButtonVariant =
  | "primary"
  | "secondary"
  | "outline"
  | "ghost"
  | "destructive";

const BASE =
  "inline-flex min-h-button-height items-center justify-center gap-2 rounded-md px-5 py-3 text-label font-medium whitespace-nowrap motion-safe:transition-colors disabled:cursor-not-allowed disabled:opacity-60";

const VARIANT: Readonly<Record<ButtonVariant, string>> = {
  primary: "bg-dusk-700 text-dusk-100 hover:bg-dusk-900",
  secondary: "bg-dusk-100 text-dusk-700 hover:bg-dusk-300",
  outline: "border border-dusk-700 bg-transparent text-dusk-700 hover:bg-dusk-100",
  ghost: "bg-transparent text-text-secondary hover:bg-ink-200 hover:text-text-primary",
  destructive: "bg-crimson-700 text-crimson-100 hover:bg-crimson-900",
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  leading?: ReactNode;
}

export function Button({
  variant = "primary",
  leading,
  className,
  children,
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={cx(BASE, VARIANT[variant], className)}
      {...props}
    >
      {leading}
      {children}
    </button>
  );
}

export interface ButtonLinkProps extends AnchorHTMLAttributes<HTMLAnchorElement> {
  variant?: ButtonVariant;
}

/** A link styled as a button; navigation never borrows a click handler. */
export function ButtonLink({
  variant = "primary",
  className,
  children,
  ...props
}: ButtonLinkProps) {
  return (
    <a className={cx(BASE, VARIANT[variant], className)} {...props}>
      {children}
    </a>
  );
}
