import { Badge, Card } from "../../../../components/primitives";

import { actionDetailCopy } from "../copy";
import {
  formatActionDateTime,
  formatMoney,
  versionCurrency,
  versionLabel,
  type ActionVersion,
} from "../format";

import { ActionParametersView } from "./action-parameters";

export interface VersionHistoryProps {
  readonly versions: readonly ActionVersion[];
  readonly locale: string;
  readonly timeZone: string;
}

/**
 * The durable proposed and approved plans (FEAT-008, Screen 16 → Version history).
 *
 * Only an edited action carries a second version; an unedited action keeps the summary alone.
 * Each version is an immutable snapshot, so both are shown with the time it was recorded and its
 * amount, and the approved one is labelled as the plan that ran.
 */
export function VersionHistory({
  versions,
  locale,
  timeZone,
}: VersionHistoryProps) {
  if (!Array.isArray(versions) || versions.length < 2) return null;

  const ordered = [...versions].sort(
    (first, second) => first.versionNumber - second.versionNumber,
  );

  return (
    <Card as="section" tone="secondary" className="flex flex-col gap-4">
      <div className="flex flex-col gap-1">
        <h2 className="font-display text-heading-2 text-text-primary">
          {actionDetailCopy.versions.heading}
        </h2>
        <p className="text-body text-text-secondary">
          {actionDetailCopy.versions.body}
        </p>
      </div>

      <ol className="flex flex-col gap-5">
        {ordered.map((version) => (
          <li
            key={version.versionNumber}
            className="flex flex-col gap-3 border-t border-border pt-4 first:border-t-0 first:pt-0"
          >
            <div className="flex flex-wrap items-baseline gap-x-3 gap-y-2">
              <Badge tone={version.source === "approved" ? "accent" : "neutral"}>
                {versionLabel(version)}
              </Badge>
              <time
                dateTime={version.createdAt}
                className="font-mono text-caption text-text-secondary"
              >
                {actionDetailCopy.versions.time}{" "}
                {formatActionDateTime(version.createdAt, locale, timeZone)}
              </time>
              <span className="font-mono text-caption text-text-primary">
                {formatMoney(
                  version.costCents,
                  versionCurrency(version, locale),
                  locale,
                )}
              </span>
            </div>

            <p className="text-body text-text-primary">{version.description}</p>

            <ActionParametersView
              parameters={version.parameters}
              locale={locale}
              timeZone={timeZone}
              omitAmount
            />
          </li>
        ))}
      </ol>
    </Card>
  );
}
