"use client";

import { useEffect, useId, useRef, type ReactNode } from "react";

import { cx } from "../../lib/cn";

export interface DialogProps {
  open: boolean;
  onClose: () => void;
  title: string;
  children?: ReactNode;
  /** The dialog's own actions; dismissal copy belongs to the screen that owns the decision. */
  footer?: ReactNode;
  className?: string;
}

/**
 * Modal built on the native `dialog` element: focus moves in on open, Escape and a backdrop press
 * dismiss, focus returns to the opener on close, and the rest of the page is inert. The browser owns
 * the focus trap, so no custom keyboard handling can drift from platform behaviour.
 */
export function Dialog({ open, onClose, title, children, footer, className }: DialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (dialog === null) return;
    if (open && !dialog.open) {
      if (typeof dialog.showModal === "function") dialog.showModal();
      else dialog.setAttribute("open", "");
    }
    if (!open && dialog.open) {
      if (typeof dialog.close === "function") dialog.close();
      else dialog.removeAttribute("open");
    }
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      className={cx(
        // Tailwind preflight zeroes the `margin` the native dialog uses to centre itself, so restore
        // it in the primitive; callers must never need an `m-auto` workaround of their own.
        "m-auto w-full max-w-xl rounded-lg border border-border bg-surface p-5 text-text-primary shadow-3 backdrop:bg-ink-900/40",
        className,
      )}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        if (event.target === dialogRef.current) onClose();
      }}
    >
      <h2 id={titleId} className="font-display text-heading-2">
        {title}
      </h2>
      {children === undefined ? null : (
        <div className="mt-3 text-body text-text-secondary">{children}</div>
      )}
      {footer === undefined ? null : (
        <div className="mt-5 flex flex-wrap justify-end gap-2">{footer}</div>
      )}
    </dialog>
  );
}
