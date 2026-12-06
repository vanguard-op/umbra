import { cx } from "@/lib/cn";

export type IndicatorTone = "neutral" | "info" | "success" | "warning" | "danger";

const TONE_CLASSES: Record<IndicatorTone, string> = {
  neutral: "bg-ink-300",
  info: "bg-dusk-500",
  success: "bg-sage-500",
  warning: "bg-clay-500",
  danger: "bg-crimson-500",
};

export interface IndicatorProps {
  readonly label: string;
  readonly tone?: IndicatorTone;
  readonly className?: string;
}

/** A labelled status dot; the label is never optional because colour is never the only carrier. */
export function Indicator({ label, tone = "neutral", className }: IndicatorProps) {
  return (
    <span className={cx("inline-flex items-center gap-2", className)}>
      <span aria-hidden="true" className={cx("size-2 shrink-0 rounded-full", TONE_CLASSES[tone])} />
      <span className="text-caption text-text-secondary">{label}</span>
    </span>
  );
}
