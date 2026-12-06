import { Button } from "../ui/button";
import { Section } from "../ui/card";
import { Skeleton } from "../ui/skeleton";

/** Screen 21 loading: skeletons in the final two-column geometry and locked actions. */
export function CaseSkeleton() {
  return (
    <div
      className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8"
      aria-busy="true"
      aria-label="Loading case"
    >
      <Skeleton className="h-3 w-40" />

      <div className="mt-5 border-y border-l-2 border-border border-l-dusk-500 bg-dusk-100 py-6 pl-4 pr-4 tablet:pl-5">
        <div className="flex flex-wrap gap-2">
          <Skeleton className="h-3 w-24" />
          <Skeleton className="h-5 w-32" />
        </div>
        <div className="mt-4 grid gap-5 desktop:grid-cols-[minmax(0,1fr)_minmax(0,0.42fr)] desktop:gap-7">
          <div>
            <Skeleton className="h-8 w-4/5" />
            <Skeleton className="mt-3 h-8 w-3/5" />
            <Skeleton className="mt-4 h-3 w-48" />
          </div>
          <div className="border-t border-dusk-300 pt-4 desktop:border-l desktop:border-t-0 desktop:pl-5 desktop:pt-0">
            <Skeleton className="h-3 w-20" />
            <Skeleton className="mt-3 h-6 w-40" />
            <Skeleton className="mt-3 h-5 w-24" />
          </div>
        </div>
      </div>

      <div className="mt-6 grid gap-6 desktop:grid-cols-[minmax(0,1.65fr)_minmax(var(--umbra-admin-aside),0.9fr)] desktop:gap-8">
        <div className="flex min-w-0 flex-col gap-6">
          <Section title="Case summary">
            <Skeleton className="h-5 w-40" />
            <Skeleton className="mt-3 h-4 w-full" />
            <Skeleton className="mt-2 h-4 w-5/6" />
            <div className="mt-4 grid grid-cols-2 gap-3">
              {[0, 1, 2, 3].map((index) => (
                <Skeleton key={index} className="h-10 w-full" />
              ))}
            </div>
          </Section>
          <Section title="Thread transcript">
            <div className="flex flex-col gap-4">
              {[0, 1, 2].map((index) => (
                <div key={index}>
                  <Skeleton className="h-5 w-32" />
                  <Skeleton className="mt-2 h-4 w-full" />
                  <Skeleton className="mt-2 h-3 w-40" />
                </div>
              ))}
            </div>
          </Section>
        </div>

        <aside className="flex min-w-0 flex-col gap-6">
          <Section title="Accounts">
            <Skeleton className="h-5 w-32" />
            <Skeleton className="mt-3 h-5 w-40" />
          </Section>
          <Section title="Account actions">
            <Skeleton className="h-4 w-full" />
            <div className="mt-3 flex flex-wrap gap-2">
              <Button variant="primary" disabled>
                Suspend shadow
              </Button>
              <Button variant="destructive" disabled>
                Suspend account
              </Button>
              <Button variant="outline" disabled>
                Warn account
              </Button>
            </div>
          </Section>
          <Section title="Safety hold">
            <Skeleton className="h-5 w-28" />
            <Skeleton className="mt-3 h-4 w-full" />
            <Skeleton className="mt-2 h-4 w-4/5" />
            <div className="mt-4 flex gap-2">
              <Button variant="secondary" disabled>
                Clear hold
              </Button>
              <Button variant="outline" disabled>
                Block message
              </Button>
            </div>
          </Section>
          <Section title="Decision">
            <Skeleton className="h-4 w-full" />
            <div className="mt-3 flex gap-2">
              <Button variant="secondary" disabled>
                Resolve case
              </Button>
              <Button variant="outline" disabled>
                Dismiss case
              </Button>
            </div>
          </Section>
        </aside>
      </div>
    </div>
  );
}
