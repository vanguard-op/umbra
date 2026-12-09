"use client";

import { useEffect } from "react";

/**
 * Brings the latest message into the first view when the thread is taller than the reading area.
 *
 * Screen 8 puts the latest agent message and the control that follows it first; on a phone the
 * exchange above it would otherwise push that pair below the fold. The move is instant, so it does
 * not violate the reduced-motion rule.
 */
export function ThreadLatest({
  enabled,
  anchorId,
}: {
  readonly enabled: boolean;
  /** The region the screen names as its focus; the latest message otherwise. */
  readonly anchorId?: string;
}) {
  useEffect(() => {
    if (!enabled) return;
    // A link that names an element on this page already moved the reader there; leave it.
    if (window.location.hash.length > 1) {
      const named = document.getElementById(
        decodeURIComponent(window.location.hash.slice(1)),
      );
      if (named !== null) return;
    }
    const anchor =
      (anchorId === undefined ? null : document.getElementById(anchorId)) ??
      document.getElementById("thread-latest") ??
      document.getElementById("thread-approval");
    if (anchor === null) return;

    const main = document.getElementById("main-content");
    const rect = anchor.getBoundingClientRect();
    const mainRect = main?.getBoundingClientRect();
    const limit = mainRect?.bottom ?? window.innerHeight;

    if (rect.top >= 0 && rect.bottom <= limit) return;

    // Move only the reading region: `scrollIntoView` also moves the document, which would hide the
    // app bar and the navigation. On desktop the reading region is the page itself.
    const scrollContainer =
      main !== null && getComputedStyle(main).overflowY !== "visible" ? main : null;
    if (scrollContainer !== null && mainRect !== undefined) {
      scrollContainer.scrollTop += rect.top - mainRect.top - 16;
      return;
    }
    window.scrollTo({ top: window.scrollY + rect.top - 16 });
  }, [anchorId, enabled]);

  return null;
}
