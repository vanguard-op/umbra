import { Skeleton } from "@/components/primitives/skeleton";
import { Card } from "@/components/primitives/surface";

import type { ReactNode } from "react";

import {
  memoryCopy,
  policyCopy,
  ruleEditorCopy,
  settingsCopy,
} from "./copy";

/**
 * Route-level loading shapes for Screens 12, 13, 17, and 18.
 *
 * Each skeleton holds the final layout's proportions so the screen never jumps when data arrives.
 * The visible shapes are decorative; the region carries one announcement for a screen reader.
 */
function LoadingRegion({
  label,
  children,
}: {
  readonly label: string;
  readonly children: ReactNode;
}) {
  return (
    <div role="status" aria-live="polite" className="flex flex-col gap-8">
      <span className="sr-only">{label}</span>
      {children}
    </div>
  );
}

function HeaderSkeleton() {
  return (
    <div className="flex flex-col gap-5" aria-hidden="true">
      <Skeleton className="h-4 w-32" />
      <div className="flex flex-col gap-2">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-4 w-full max-w-xl" />
      </div>
    </div>
  );
}

export function SettingsSkeleton() {
  return (
    <LoadingRegion label={settingsCopy.loading}>
      <HeaderSkeleton />
      <div className="grid items-start gap-4 tablet:gap-6 desktop:grid-cols-2">
        <div aria-hidden="true">
          <Card className="flex flex-col gap-4">
            <Skeleton className="h-6 w-40" />
            {[0, 1, 2, 3].map((index) => (
              <div key={index} className="flex flex-col gap-2">
                <Skeleton className="h-3 w-24" />
                <Skeleton className="h-12 w-full" />
              </div>
            ))}
            <Skeleton className="h-12 w-40" />
          </Card>
        </div>
        <div aria-hidden="true">
          <Card className="flex flex-col gap-4">
            <Skeleton className="h-6 w-32" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-12 w-full" />
            {[0, 1, 2].map((index) => (
              <Skeleton key={index} className="h-12 w-full" />
            ))}
          </Card>
        </div>
      </div>
      <div className="flex flex-col gap-3" aria-hidden="true">
        <Skeleton className="h-6 w-32" />
        {[0, 1, 2].map((index) => (
          <Skeleton key={index} className="h-14 w-full" />
        ))}
      </div>
      <div aria-hidden="true">
        <Card className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Skeleton className="h-6 w-40" />
            <Skeleton className="h-4 w-full max-w-xl" />
          </div>
          <div className="grid gap-5 desktop:grid-cols-2">
            {[0, 1].map((index) => (
              <div key={index} className="flex flex-col gap-2">
                <Skeleton className="h-3 w-24" />
                <Skeleton className="h-12 w-full" />
                <Skeleton className="h-12 w-full" />
                <Skeleton className="h-12 w-full" />
              </div>
            ))}
          </div>
          <Skeleton className="h-12 w-36" />
        </Card>
      </div>
      <DevicesSkeleton />
      <ReportsSkeleton />
    </LoadingRegion>
  );
}

/** The Device section's own fallback while its server read streams. */
export function DevicesSkeleton() {
  return (
    <section
      aria-busy="true"
      aria-label={settingsCopy.devices.loading}
      className="flex flex-col gap-4 border-t border-border pt-6"
    >
      <div className="flex flex-col gap-2" aria-hidden="true">
        <Skeleton className="h-6 w-24" />
        <Skeleton className="h-4 w-full max-w-xl" />
      </div>
      <div className="flex flex-col" aria-hidden="true">
        {[0, 1].map((index) => (
          <div
            key={index}
            className="flex items-center justify-between gap-4 border-t border-border py-4"
          >
            <div className="flex flex-col gap-2">
              <Skeleton className="h-4 w-40" />
              <Skeleton className="h-3 w-48" />
            </div>
            <Skeleton className="h-10 w-20" />
          </div>
        ))}
      </div>
    </section>
  );
}

/** The Reports section's own fallback while its server read streams. */
export function ReportsSkeleton() {
  return (
    <section
      aria-busy="true"
      aria-label={settingsCopy.reports.loading}
      className="flex flex-col gap-4 border-t border-border pt-6"
    >
      <div className="flex flex-col gap-2" aria-hidden="true">
        <Skeleton className="h-6 w-40" />
        <Skeleton className="h-4 w-full max-w-xl" />
      </div>
      <div className="flex flex-col gap-3" aria-hidden="true">
        {[0, 1, 2].map((index) => (
          <div key={index} className="flex flex-col gap-2 border-t border-border py-4">
            <div className="flex justify-between gap-4">
              <Skeleton className="h-4 w-40" />
              <Skeleton className="h-6 w-20" />
            </div>
            <Skeleton className="h-4 w-full" />
          </div>
        ))}
      </div>
    </section>
  );
}

export function PolicySkeleton() {
  return (
    <LoadingRegion label={policyCopy.loading}>
      <HeaderSkeleton />
      <div className="grid gap-8 desktop:grid-cols-9">
        <div className="flex flex-col gap-4 desktop:col-span-5" aria-hidden="true">
          <Skeleton className="h-6 w-56" />
          <Skeleton className="h-4 w-full" />
          {[0, 1, 2, 3].map((index) => (
            <div key={index} className="flex items-center justify-between gap-4 py-2">
              <Skeleton className="h-4 w-32" />
              <Skeleton className="h-6 w-24" />
            </div>
          ))}
        </div>
        <div className="flex flex-col gap-4 desktop:col-span-4" aria-hidden="true">
          <Skeleton className="h-6 w-32" />
          {[0, 1, 2].map((index) => (
            <div key={index} className="flex flex-col gap-2 py-2">
              <Skeleton className="h-4 w-24" />
              <Skeleton className="h-3 w-40" />
            </div>
          ))}
        </div>
      </div>
    </LoadingRegion>
  );
}

export function RuleEditorSkeleton() {
  return (
    <LoadingRegion label={ruleEditorCopy.loading}>
      <HeaderSkeleton />
      <div className="grid gap-8 desktop:grid-cols-3">
        <div className="flex flex-col gap-5 desktop:col-span-2" aria-hidden="true">
          <Skeleton className="h-28 w-full" />
          {[0, 1, 2].map((index) => (
            <div key={index} className="flex flex-col gap-2">
              <Skeleton className="h-3 w-24" />
              <Skeleton className="h-12 w-full" />
            </div>
          ))}
          <div className="flex gap-3">
            <Skeleton className="h-12 flex-1" />
            <Skeleton className="h-12 flex-1" />
          </div>
          <Skeleton className="h-12 w-48" />
        </div>
        <div className="hidden flex-col gap-3 desktop:flex" aria-hidden="true">
          <Skeleton className="h-40 w-full" />
        </div>
      </div>
    </LoadingRegion>
  );
}

export function MemorySkeleton() {
  return (
    <LoadingRegion label={memoryCopy.loading}>
      <HeaderSkeleton />
      <div className="flex flex-col gap-6" aria-hidden="true">
        {[0, 1, 2, 3].map((index) => (
          <div key={index} className="flex flex-col gap-2">
            <Skeleton className="h-4 w-28" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-3 w-48" />
          </div>
        ))}
      </div>
    </LoadingRegion>
  );
}
