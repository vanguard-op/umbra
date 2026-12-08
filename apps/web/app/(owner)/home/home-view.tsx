import Link from "next/link";

import {
  Alert,
  Badge,
  ButtonLink,
  Card,
  EmptyState,
  focusRing,
  type BadgeTone,
} from "../../../components/primitives";
import { cx } from "../../../lib/cn";

import { homeCopy } from "./copy";
import { DigestTelemetry } from "./digest-telemetry";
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

export interface HomeDigestItemView {
  readonly id: string;
  readonly label: string;
  readonly href: string;
  readonly meta?: string;
}

export interface HomeDigestView {
  readonly timeLabel: string | null;
  readonly digestHour: number | null;
  readonly actions: readonly HomeDigestItemView[];
  readonly threads: readonly HomeDigestItemView[];
  readonly waiting: {
    readonly count: number;
    readonly href: string | null;
  };
  readonly hasActivity: boolean;
  readonly moreHref: string;
  readonly actionsError: boolean;
}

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

const DIGEST_PREVIEW = 3;

function DigestItem({ item }: { readonly item: HomeDigestItemView }) {
  return (
    <li>
      <Link
        href={item.href}
        className={cx("flex flex-col gap-1 rounded-sm py-1", focusRing)}
      >
        <span className="line-clamp-2 text-body text-text-primary">{item.label}</span>
        {item.meta === undefined ? null : (
          <span className="font-mono text-caption text-text-secondary">{item.meta}</span>
        )}
      </Link>
    </li>
  );
}

function DigestMore({
  href,
  label,
}: {
  readonly href: string;
  readonly label: string;
}) {
  return (
    <Link
      href={href}
      className={cx("w-fit text-label text-dusk-500 underline-offset-2 rounded-sm hover:underline", focusRing)}
    >
      {label}
    </Link>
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
  const completedPreview = digest.actions.slice(0, DIGEST_PREVIEW);
  const resolvedPreview = digest.threads.slice(0, DIGEST_PREVIEW);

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
            ) : null}

            <Card tone="secondary" className="flex flex-col gap-4">
              {digest.digestHour === null ? null : (
                <DigestTelemetry
                  digestHour={digest.digestHour}
                  enabled={digest.hasActivity}
                />
              )}
              <div className="flex flex-col gap-1">
                <p className="font-mono text-caption text-text-secondary">
                  {homeCopy.digest.label}
                </p>
                <h3 className="text-heading-2 text-text-primary">{homeCopy.digest.title}</h3>
                <p className="text-body text-text-secondary">
                  {digestError
                    ? homeCopy.digest.scheduleUnknown
                    : digest.timeLabel === null
                      ? homeCopy.digest.disabled
                      : homeCopy.digest.body(digest.timeLabel)}
                </p>
              </div>

              {digest.hasActivity ? (
                <div className="grid gap-5 phablet:grid-cols-3">
                  <section
                    aria-labelledby="home-digest-waiting"
                    className="flex min-w-0 flex-col gap-2"
                  >
                    <h4 id="home-digest-waiting" className="text-label text-text-primary">
                      {homeCopy.digest.waiting}
                    </h4>
                    {digest.waiting.count === 0 || digest.waiting.href === null ? (
                      <p className="text-body text-text-secondary">
                        {homeCopy.digest.waitingEmpty}
                      </p>
                    ) : (
                      <DigestMore
                        href={digest.waiting.href}
                        label={homeCopy.digest.waitingLink(digest.waiting.count)}
                      />
                    )}
                  </section>

                  <section
                    aria-labelledby="home-digest-completed"
                    className="flex min-w-0 flex-col gap-2"
                  >
                    <h4 id="home-digest-completed" className="text-label text-text-primary">
                      {homeCopy.digest.completed}
                    </h4>
                    {digest.actionsError ? (
                      <Alert
                        tone="error"
                        title={homeCopy.digest.completedError}
                        action={<RetryButton label={homeCopy.errors.retry} />}
                      >
                        {homeCopy.errors.body}
                      </Alert>
                    ) : digest.actions.length === 0 ? (
                      <p className="text-body text-text-secondary">
                        {homeCopy.digest.completedEmpty}
                      </p>
                    ) : digest.actions.length > 20 ? (
                      <p className="text-body text-text-secondary">
                        {homeCopy.digest.grouped(digest.actions.length)}
                      </p>
                    ) : (
                      <>
                        <ul className="flex flex-col gap-1">
                          {completedPreview.map((item) => (
                            <DigestItem key={item.id} item={item} />
                          ))}
                        </ul>
                        {digest.actions.length > DIGEST_PREVIEW ? (
                          <DigestMore
                            href={digest.moreHref}
                            label={homeCopy.digest.completedMore(digest.actions.length)}
                          />
                        ) : null}
                      </>
                    )}
                  </section>

                  <section
                    aria-labelledby="home-digest-resolved"
                    className="flex min-w-0 flex-col gap-2"
                  >
                    <h4 id="home-digest-resolved" className="text-label text-text-primary">
                      {homeCopy.digest.resolved}
                    </h4>
                    {digest.threads.length === 0 ? (
                      <p className="text-body text-text-secondary">
                        {homeCopy.digest.resolvedEmpty}
                      </p>
                    ) : (
                      <ul className="flex flex-col gap-1">
                        {resolvedPreview.map((item) => (
                          <DigestItem key={item.id} item={item} />
                        ))}
                      </ul>
                    )}
                  </section>
                </div>
              ) : (
                <p className="text-body text-text-secondary">{homeCopy.digest.nothingYet}</p>
              )}

              <div className="flex flex-wrap gap-2">
                <ButtonLink variant="ghost" href={digest.moreHref} className="px-0">
                  {homeCopy.digest.actionLog}
                </ButtonLink>
                <ButtonLink variant="ghost" href="/settings" className="px-0">
                  {homeCopy.digest.settings}
                </ButtonLink>
              </div>
            </Card>
          </section>
        </>
      )}
    </div>
  );
}
