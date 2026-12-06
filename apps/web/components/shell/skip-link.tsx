import { focusRing } from "@/components/primitives/focus";

export interface SkipLinkProps {
  readonly label: string;
}

/** First tab stop on every shell; visible only while focused. */
export function SkipLink({ label }: SkipLinkProps) {
  return (
    <a
      href="#main-content"
      className={`sr-only focus:not-sr-only focus:fixed focus:top-4 focus:left-4 focus:z-50 focus:rounded-md focus:bg-surface focus:px-4 focus:py-3 focus:text-label focus:text-text-primary focus:shadow-2 ${focusRing}`}
    >
      {label}
    </a>
  );
}
