import { Card, Skeleton, SkeletonText } from "../../../components/primitives";

import {
  memoryCopy,
  policyCopy,
  ruleEditorCopy,
  settingsCopy,
} from "./copy";

function LoadingLabel({ children }: { children: string }) {
  return (
    <p role="status" className="sr-only">
      {children}
    </p>
  );
}

function ScreenHeading({ title }: { title: string }) {
  return (
    <div className="flex flex-col gap-2">
      <Skeleton className="h-4 w-24" />
      <h1 className="font-display text-display-2">{title}</h1>
      <SkeletonText lines={2} className="max-w-xl" />
    </div>
  );
}

/** Route-level loading state for Settings (Screen 18): skeleton cards and a disabled Save. */
export function SettingsSkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-6 pb-16">
      <LoadingLabel>{settingsCopy.loading}</LoadingLabel>
      <ScreenHeading title={settingsCopy.title} />
      <div className="grid gap-6 desktop:grid-cols-3">
        <Card className="desktop:col-span-2">
          <SkeletonText lines={5} />
          <Skeleton className="mt-4 h-button-height w-40" />
        </Card>
        <div className="flex flex-col gap-6">
          <Card>
            <SkeletonText lines={3} />
          </Card>
          <Card>
            <SkeletonText lines={3} />
          </Card>
        </div>
      </div>
    </div>
  );
}

/** Route-level loading state for Policy (Screen 12): the default card plus three skeleton rows. */
export function PolicySkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16">
      <LoadingLabel>{policyCopy.loading}</LoadingLabel>
      <ScreenHeading title={policyCopy.title} />
      <Card>
        <SkeletonText lines={4} />
      </Card>
      <div className="flex flex-col gap-2">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-16 w-full" />
        <Skeleton className="h-16 w-full" />
        <Skeleton className="h-16 w-full" />
      </div>
    </div>
  );
}

/** Route-level loading state for the rule editor (Screen 13): skeletons and a disabled Save. */
export function RuleEditorSkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16">
      <LoadingLabel>{ruleEditorCopy.loading}</LoadingLabel>
      <ScreenHeading title={ruleEditorCopy.editTitle} />
      <Card>
        <SkeletonText lines={6} />
      </Card>
      <Card>
        <SkeletonText lines={3} />
      </Card>
      <div className="flex gap-2">
        <Skeleton className="h-button-height w-32" />
        <Skeleton className="h-button-height w-32" />
      </div>
    </div>
  );
}

/** Route-level loading state for Shadow Memory (Screen 17): skeleton rows with kind labels. */
export function MemorySkeleton() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 pb-16">
      <LoadingLabel>{memoryCopy.loading}</LoadingLabel>
      <ScreenHeading title={memoryCopy.title} />
      <Card>
        <div className="flex flex-col gap-4">
          {Array.from({ length: 4 }, (_, index) => (
            <div key={index} className="flex flex-col gap-2">
              <Skeleton className="h-4 w-20" />
              <SkeletonText lines={2} />
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
