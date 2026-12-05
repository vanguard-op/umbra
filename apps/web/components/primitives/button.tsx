import type { ButtonHTMLAttributes, ReactNode } from "react";

import { cx } from "../../lib/cn";

import styles from "./button.module.css";

export type ButtonVariant = "primary" | "secondary" | "outline" | "ghost" | "destructive";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  /** Disables the control and exposes progress while a submission is in flight. */
  loading?: boolean;
  fullWidth?: boolean;
  leading?: ReactNode;
}

/**
 * Token-bound button. The five variants come from `branding.md` → Component Tokens; the rendered
 * height, radius, padding, and every state are CSS variables emitted by `@umbra/design`.
 */
export function Button({
  variant = "primary",
  loading = false,
  fullWidth = false,
  leading,
  className,
  children,
  disabled,
  type = "button",
  ...rest
}: ButtonProps) {
  return (
    <button
      {...rest}
      type={type}
      className={cx(styles.button, styles[variant], fullWidth && styles.fullWidth, className)}
      disabled={disabled === true || loading}
      aria-busy={loading || undefined}
    >
      {loading ? <span className={styles.spinner} aria-hidden="true" /> : leading}
      {children}
    </button>
  );
}
