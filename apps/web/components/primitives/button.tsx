import Link from "next/link";
import type { ComponentProps, ReactNode } from "react";

import { cx } from "@/lib/cn";

import { Icon } from "./icon";
import { focusRing } from "./focus";

export type ButtonVariant = "primary" | "secondary" | "outline" | "ghost" | "destructive";

/**
 * Variant rules come from branding.md → Component Tokens. Every variant keeps the declared
 * button height (48 on touch, 44 on pointer) and the label type role, so text expansion wraps
 * inside the control instead of clipping.
 */
const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-dusk-700 text-dusk-100 hover:bg-dusk-900 active:bg-dusk-900 disabled:bg-dusk-700 disabled:text-dusk-100",
  secondary:
    "bg-dusk-100 text-dusk-700 hover:bg-dusk-300 hover:text-dusk-900 active:bg-dusk-300 active:text-dusk-900 disabled:bg-dusk-100 disabled:text-dusk-700",
  outline:
    "border border-dusk-700 bg-transparent text-dusk-700 hover:bg-dusk-100 active:bg-dusk-300 active:text-dusk-900 disabled:border-ink-300 disabled:text-ink-300",
  ghost:
    "bg-transparent text-text-secondary hover:bg-surface-secondary hover:text-text-primary active:bg-ink-200 disabled:text-text-secondary",
  destructive:
    "bg-crimson-700 text-crimson-100 hover:bg-crimson-900 active:bg-crimson-900 disabled:bg-crimson-700 disabled:text-crimson-100",
};

const BASE_CLASSES =
  "inline-flex min-h-button-height items-center justify-center gap-2 rounded-md px-5 py-3 text-center text-label transition-colors duration-150 motion-reduce:transition-none disabled:cursor-not-allowed disabled:opacity-60";

export function buttonClassName(variant: ButtonVariant = "primary", className?: string): string {
  return cx(BASE_CLASSES, VARIANT_CLASSES[variant], focusRing, className);
}

export interface ButtonProps extends Omit<ComponentProps<"button">, "className"> {
  readonly variant?: ButtonVariant;
  readonly className?: string;
  readonly isPending?: boolean;
  readonly children: ReactNode;
}

export function Button({
  variant = "primary",
  className,
  isPending = false,
  disabled,
  type = "button",
  children,
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={buttonClassName(variant, className)}
      disabled={disabled === true || isPending}
      aria-busy={isPending || undefined}
      {...rest}
    >
      {isPending ? (
        <Icon
          name="loader"
          size="sm"
          className="animate-spin motion-reduce:animate-none"
        />
      ) : null}
      {children}
    </button>
  );
}

export interface ButtonLinkProps extends Omit<ComponentProps<typeof Link>, "className"> {
  readonly variant?: ButtonVariant;
  readonly className?: string;
  readonly children: ReactNode;
}

export function ButtonLink({
  variant = "primary",
  className,
  children,
  ...rest
}: ButtonLinkProps) {
  return (
    <Link className={buttonClassName(variant, className)} {...rest}>
      {children}
    </Link>
  );
}

export interface IconButtonProps extends Omit<ComponentProps<"button">, "className" | "children"> {
  readonly icon: ComponentProps<typeof Icon>["name"];
  /** The control has no visible text, so the name is required. */
  readonly label: string;
  readonly className?: string;
  readonly variant?: "quiet" | "solid";
}

/** A square control that keeps the touch target even when the glyph is small. */
export function IconButton({
  icon,
  label,
  className,
  variant = "quiet",
  type = "button",
  ...rest
}: IconButtonProps) {
  return (
    <button
      type={type}
      aria-label={label}
      className={cx(
        "inline-flex size-button-height shrink-0 items-center justify-center rounded-md transition-colors duration-150 motion-reduce:transition-none disabled:cursor-not-allowed disabled:opacity-60",
        focusRing,
        variant === "quiet"
          ? "text-text-secondary hover:bg-surface-secondary hover:text-text-primary"
          : "bg-dusk-700 text-dusk-100 hover:bg-dusk-900",
        className,
      )}
      {...rest}
    >
      <Icon name={icon} />
    </button>
  );
}
