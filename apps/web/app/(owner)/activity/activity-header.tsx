import Link from "next/link";

import { Icon } from "../../../components/primitives";
import { focusRing } from "../../../components/primitives/focus";
import { cx } from "../../../lib/cn";

export interface ActivityHeaderProps {
  readonly backHref: string;
  readonly backLabel: string;
  readonly title: string;
  readonly intro?: string;
}

/**
 * The activity group's app bar (Screens 15 and 16): a quiet back link and the screen title on the
 * display face. The owner shell already owns the page frame and navigation, so this header never
 * repeats a landmark or a skip link.
 */
export function ActivityHeader({ backHref, backLabel, title, intro }: ActivityHeaderProps) {
  return (
    <header className="flex flex-col gap-5">
      <Link
        href={backHref}
        className={cx(
          "inline-flex min-h-button-height w-fit items-center gap-2 rounded-md pr-3 text-label text-text-secondary transition-colors duration-150 motion-reduce:transition-none hover:text-text-primary",
          focusRing,
        )}
      >
        <Icon name="chevron-left" size="sm" />
        {backLabel}
      </Link>
      <div className="flex flex-col gap-2">
        <h1 className="font-display text-display-2 text-text-primary">{title}</h1>
        {intro === undefined ? null : (
          <p className="max-w-2xl text-body-lg text-text-secondary">{intro}</p>
        )}
      </div>
    </header>
  );
}
