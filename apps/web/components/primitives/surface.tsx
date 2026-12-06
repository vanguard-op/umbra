import type { ReactNode } from "react";

import { cx } from "@/lib/cn";

export type SurfaceTone = "page" | "secondary" | "tint" | "deep";
export type SurfaceElevation = 0 | 1 | 2 | 3 | 4;
export type SurfaceElement = "div" | "section" | "article";

const TONE_CLASSES: Record<SurfaceTone, string> = {
  page: "bg-surface text-text-primary",
  secondary: "bg-surface-secondary text-text-primary",
  tint: "bg-dusk-100 text-dusk-900",
  deep: "bg-dusk-900 text-dusk-100",
};

const ELEVATION_CLASSES: Record<SurfaceElevation, string> = {
  0: "",
  1: "shadow-1",
  2: "shadow-2",
  3: "shadow-3",
  4: "shadow-4",
};

export interface SurfaceProps {
  readonly children: ReactNode;
  readonly as?: SurfaceElement;
  readonly tone?: SurfaceTone;
  /**
   * Shadows are reserved for layers that float above the page. A card at rest stays flat and
   * separates from the canvas by its shade and one hairline.
   */
  readonly elevation?: SurfaceElevation;
  readonly bordered?: boolean;
  readonly rounded?: "none" | "sm" | "md" | "lg";
  readonly className?: string;
}

const ROUNDED_CLASSES = {
  none: "",
  sm: "rounded-sm",
  md: "rounded-md",
  lg: "rounded-lg",
} as const;

export function Surface({
  children,
  as: Element = "div",
  tone = "page",
  elevation = 0,
  bordered = false,
  rounded = "md",
  className,
}: SurfaceProps) {
  return (
    <Element
      className={cx(
        TONE_CLASSES[tone],
        ELEVATION_CLASSES[elevation],
        bordered ? "border border-border" : null,
        ROUNDED_CLASSES[rounded],
        className,
      )}
    >
      {children}
    </Element>
  );
}

export interface CardProps {
  readonly children: ReactNode;
  readonly as?: SurfaceElement;
  readonly tone?: Exclude<SurfaceTone, "deep">;
  readonly className?: string;
}

/**
 * One flat plane for a single group of content. A card never contains another card: a nested
 * group uses a heading and spacing instead.
 */
export function Card({ children, as = "div", tone = "page", className }: CardProps) {
  return (
    <Surface as={as} tone={tone} bordered className={cx("p-4 tablet:p-5", className)}>
      {children}
    </Surface>
  );
}
