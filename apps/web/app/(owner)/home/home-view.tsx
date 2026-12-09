import {
  Alert,
  Badge,
  ButtonLink,
  Card,
  EmptyState,
  type BadgeTone,
} from "../../../components/primitives";
import type { DigestCounts } from "../../../lib/digest";

import { homeCopy } from "./copy";
import { OfflineNotice, RetryButton } from "./notices";
import { ShadowCard, type ShadowCardView } from "./shadow-card";
import type { ShadowStartState } from "./shadow-thread-actions";
import { ThreadRow, type ThreadRowData } from "./thread-row";

export interface HomeDecisionView {
  readonly threadId: string;
  readonly description: string;
  readonly categoryLabel: string;
  readonly costLabel: string;
  readonly riskLabel: string;
  readonly riskTone: BadgeTone;
  readonly expiresLabel: string;
  readonly count: number;
}

export type HomeDigestView =
  | { readonly kind: "newest"; readonly counts: DigestCounts; readonly builtLabel: string }
  | {
      readonly kind: "held";
      readonly counts: DigestCounts;
      readonly resumeLabel: string | null;
    }
  | { readonly kind: "failed" }
  | {
      readonly kind: "empty";
      readonly nextHourLabel: string | null;
      readonly enabled: boolean;
    };

export interface HomeViewProps {
  readonly displayName: string | undefined;
  readonly decision: HomeDecisionView | null;
  readonly decisionError: boolean;
  readonly threads: readonly ThreadRowData[];
  readonly threadsError: boolean;
  readonly digest: HomeDigestView;
  readonly digestError: boolean;
  readonly shadow: ShadowCardView;
  readonly shadowError: boolean;
  readonly onStartShadow: (state: ShadowStartState) => Promise<ShadowStartState>;
  readonly empty: boolean;
}

const DIGEST_COUNTS = [
  ["pending_approval", "pendingApproval"],
  ["resolved_thread", "resolvedThread"],
  ["executed_action", "executedAction"],
  ["unfinished", "unfinished"],
] as const;

function DigestCounts({ counts }: { readonly counts: DigestCounts }) {
  const rows = DIGEST_COUNTS.map(([category, key]) => ({
    category,
    label: homeCopy.digest.groups[category],
    value: counts[key],
  })).filter((row) => row.value > 0);

  if (rows.length === 0) {
    return <p className="text-body text-text-secondary">{homeCopy.digest.nothingYet}</p>;
  }

  return (
    <dl className="grid grid-cols-2 gap-4 phablet:grid-cols-4">
      {rows.map((row) => (
        <div key={row.category} className="flex flex-col-reverse gap-1">
          <dt className="text-caption text-text-secondary">{row.label}</dt>
          <dd className="font-display text-heading-1 text-text-primary">{row.value}</dd>
        </div>
      ))}
    </dl>
  );
}

/**
 * Screen 6, Home. The one card that needs a decision owns the first view (Screen 6 → Visual
 * Focus); the active threads and the day's digest follow at section scale, and each failed
 * section retries in place without taking the rest of the screen down (FEAT-012).
 */
export function HomeView({
  displayName,
  decision,
  decisionError,
  threads,
  threadsError,
  digest,
  digestError,
  shadow,
  shadowError,
  onStartShadow,
  empty,
}: HomeViewProps) {
  const shadowSection = shadowError ? (
    <Alert
      tone="error"
      title={homeCopy.errors.shadowTitle}
      action={<RetryButton label={homeCopy.errors.retry} />}
    >
      {homeCopy.errors.body}
    </Alert>
  ) : (
    <ShadowCard card={shadow} onStart={onStartShadow} />
  );

  return (
    <div className="flex flex-col gap-8">
      <header className="flex flex-col gap-2">
        <h1 className="text-heading-1 text-text-primary">{homeCopy.greeting(displayName)}</h1>
        <p className="text-body text-text-secondary">{homeCopy.subtitle}</p>
      </header>

      <OfflineNotice title={homeCopy.offline.title} body={homeCopy.offline.body} />

      {empty ? (
        <>
          <EmptyState
            title={homeCopy.empty.title}
            body={homeCopy.empty.body}
            headingLevel={2}
          />
          {shadowSection}
          <div className="flex justify-center">
            <ButtonLink href="/friends/invite">{homeCopy.empty.action}</ButtonLink>
          </div>
        </>
      ) : (
        <>
          <section aria-labelledby="home-decision-heading" className="flex flex-col gap-3">
            <h2 id="home-decision-heading" className="sr-only">
              {homeCopy.decision.label}
            </h2>

            {decisionError ? (
              <Alert
                tone="error"
                title={homeCopy.errors.approvalsTitle}
                action={<RetryButton label={homeCopy.errors.retry} />}
              >
                {homeCopy.errors.body}
              </Alert>
            ) : decision === null ? (
              <p className="text-body text-text-secondary">
                {homeCopy.decision.none}{" "}
                <span className="text-text-primary">{homeCopy.decision.noneBody}</span>
              </p>
            ) : (
              <Card className="flex flex-col gap-4 border-dusk-300 p-5 tablet:p-6 desktop:p-8">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <p className="font-mono text-caption text-dusk-700">
                    {homeCopy.decision.label}
                  </p>
                  <p className="font-mono text-caption text-text-secondary">
                    {homeCopy.decision.count(decision.count)}
                  </p>
                </div>

                <h3 className="max-w-2xl text-display-2 text-text-primary">
                  {decision.description}
                </h3>

                <div className="flex flex-wrap items-center gap-3">
                  <Badge tone={decision.riskTone}>{decision.riskLabel}</Badge>
                  <span className="text-caption text-text-secondary">
                    {decision.categoryLabel}
                  </span>
                  <span className="font-mono text-caption text-text-primary">
                    {decision.costLabel}
                  </span>
                  <span className="font-mono text-caption text-text-secondary">
                    {decision.expiresLabel}
                  </span>
                </div>

                <p className="text-body text-text-secondary">{homeCopy.decision.detail}</p>

                <div>
                  <ButtonLink href={`/threads/${decision.threadId}`}>
                    {homeCopy.decision.review(decision.count)}
                  </ButtonLink>
                </div>
              </Card>
            )}
          </section>

          {shadowSection}

          <section aria-labelledby="home-threads-heading" className="flex flex-col gap-3">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h2 id="home-threads-heading" className="text-heading-2 text-text-primary">
                {homeCopy.threads.heading}
              </h2>
              <ButtonLink variant="ghost" href="/threads">
                {homeCopy.threads.all}
              </ButtonLink>
            </div>

            {threadsError ? (
              <Alert
                tone="error"
                title={homeCopy.errors.threadsTitle}
                action={<RetryButton label={homeCopy.errors.retry} />}
              >
                {homeCopy.errors.body}
              </Alert>
            ) : threads.length === 0 ? (
              <p className="text-body text-text-secondary">
                {homeCopy.threads.empty}{" "}
                <ButtonLink variant="ghost" href="/friends" className="px-0">
                  {homeCopy.threads.friends}
                </ButtonLink>
              </p>
            ) : (
              <ul className="flex flex-col border-t border-border">
                {threads.map((row) => (
                  <ThreadRow key={row.href} row={row} />
                ))}
              </ul>
            )}
          </section>

          <section aria-labelledby="home-digest-heading" className="flex flex-col gap-3">
            <h2 id="home-digest-heading" className="sr-only">
              {homeCopy.digest.label}
            </h2>

            {digestError ? (
              <Alert
                tone="error"
                title={homeCopy.errors.digestTitle}
                action={<RetryButton label={homeCopy.errors.retry} />}
              >
                {homeCopy.errors.body}
              </Alert>
            ) : (
              <Card tone="secondary" className="flex flex-col gap-4">
                <div className="flex flex-col gap-1">
                  <p className="font-mono text-caption text-text-secondary">
                    {homeCopy.digest.label}
                  </p>
                  <h3 className="text-heading-2 text-text-primary">
                    {homeCopy.digest.title}
                  </h3>
                  {digest.kind === "empty" ? null : digest.kind === "newest" ? (
                    <p className="font-mono text-caption text-text-secondary">
                      {homeCopy.digest.newestBody(digest.builtLabel)}
                    </p>
                  ) : null}
                </div>

                {digest.kind === "empty" ? (
                  <>
                    <p className="text-body text-text-secondary">
                      {digest.enabled
                        ? digest.nextHourLabel === null
                          ? homeCopy.digest.emptyBodyNoTime
                          : homeCopy.digest.emptyBody(digest.nextHourLabel)
                        : homeCopy.digest.disabled}
                    </p>
                    <div>
                      <ButtonLink variant="outline" href="/settings">
                        {homeCopy.digest.settings}
                      </ButtonLink>
                    </div>
                  </>
                ) : digest.kind === "failed" ? (
                  <>
                    <Alert tone="error" title={homeCopy.digest.failedTitle}>
                      {homeCopy.digest.failedBody}
                    </Alert>
                    <div>
                      <ButtonLink href="/digest">{homeCopy.digest.retry}</ButtonLink>
                    </div>
                  </>
                ) : (
                  <>
                    {digest.kind === "held" ? (
                      <Alert tone="warning" title={homeCopy.digest.heldTitle}>
                        {digest.resumeLabel === null
                          ? homeCopy.digest.heldBodyNoTime
                          : homeCopy.digest.heldBody(digest.resumeLabel)}
                      </Alert>
                    ) : null}
                    <DigestCounts counts={digest.counts} />
                    <div>
                      <ButtonLink href="/digest">{homeCopy.digest.open}</ButtonLink>
                    </div>
                  </>
                )}
              </Card>
            )}
          </section>
        </>
      )}
    </div>
  );
}
