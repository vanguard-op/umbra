import { Icon } from "@/components/primitives/icon";
import { Surface } from "@/components/primitives/surface";

import { privacyDataCopy } from "../copy";

/**
 * Screen 24's static planes: the deletion window and the consequences the confirmation states
 * (FEAT-015, Flow 8). They carry no state, so the route's loading fallback and the interactive view
 * render the same words.
 */

/** The screen's visual focus: the deletion window owns the first view on every device class. */
export function DeletionWindow() {
  return (
    <Surface
      as="section"
      aria-labelledby="deletion-window-heading"
      tone="tint"
      bordered
      className="flex flex-col gap-3 p-5 tablet:p-6 desktop:p-8"
    >
      <p className="text-label text-dusk-700">{privacyDataCopy.deletionWindow.eyebrow}</p>
      <h2
        id="deletion-window-heading"
        className="max-w-3xl font-display text-heading-1 text-dusk-900"
      >
        {privacyDataCopy.deletionWindow.heading}
      </h2>
      <p className="max-w-2xl text-body-lg text-dusk-900">
        {privacyDataCopy.deletionWindow.body}
      </p>
    </Surface>
  );
}

/** The consequences the confirmation must name before the owner can accept deletion. */
export function DeletionConsequences() {
  return (
    <div className="flex flex-col gap-3">
      <h3 className="text-label text-text-primary">
        {privacyDataCopy.delete.consequencesHeading}
      </h3>
      <ul className="flex flex-col gap-2">
        {privacyDataCopy.delete.consequences.map((consequence) => (
          <li
            key={consequence}
            className="flex items-start gap-2 text-body text-text-secondary"
          >
            <Icon name="close" size="sm" className="mt-1 text-crimson-700" />
            <span className="min-w-0">{consequence}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
