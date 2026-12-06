"use client";

import { useEffect, useId, useRef, type ReactNode } from "react";

import { cx } from "@/lib/cn";

import { IconButton } from "./button";
import styles from "./dialog.module.css";

export interface DialogProps {
  readonly open: boolean;
  readonly onClose: () => void;
  readonly title: string;
  readonly description?: string;
  readonly dismissLabel: string;
  readonly children?: ReactNode;
  readonly footer?: ReactNode;
  readonly className?: string;
}

/**
 * Modal dialog on the native `dialog` element so focus moves into the panel, Escape closes it, and
 * focus returns to the opener without a hand-written trap. Motion is one short fade and rise,
 * disabled under `prefers-reduced-motion`.
 */
export function Dialog({
  open,
  onClose,
  title,
  description,
  dismissLabel,
  children,
  footer,
  className,
}: DialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const descriptionId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (dialog === null) return;

    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      {...(description === undefined ? {} : { "aria-describedby": descriptionId })}
      className={cx(styles.dialog, "text-text-primary")}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        if (event.target === dialogRef.current) onClose();
      }}
    >
      <div
        className={cx(
          styles.panel,
          "flex w-full flex-col rounded-lg border border-border bg-surface shadow-4",
          className,
        )}
      >
        <div className="flex shrink-0 items-start justify-between gap-4 p-5 pb-3 desktop:p-6 desktop:pb-3">
          <div className="flex min-w-0 flex-col gap-1">
            <h2 id={titleId} className="text-heading-2">
              {title}
            </h2>
            {description === undefined ? null : (
              <p id={descriptionId} className="text-body text-text-secondary">
                {description}
              </p>
            )}
          </div>
          <IconButton icon="close" label={dismissLabel} onClick={onClose} />
        </div>

        {children === undefined ? null : (
          <div className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-5 py-3 desktop:px-6">
            {children}
          </div>
        )}

        {footer === undefined ? null : (
          <div className="flex shrink-0 flex-col gap-2 border-t border-border p-5 phablet:flex-row phablet:justify-end desktop:p-6">
            {footer}
          </div>
        )}
      </div>
    </dialog>
  );
}
