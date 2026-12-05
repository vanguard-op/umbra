import { EmptyState, InlineLink } from "../ui";

export interface CaseMissingProps {
  caseId: string;
}

/**
 * Declared not-found state (Screen 21, Empty). The notice never confirms whether
 * the case exists outside the caller's scope; every path reads the same.
 */
export function CaseMissing({ caseId }: CaseMissingProps) {
  return (
    <div className="flex flex-col gap-4">
      <nav aria-label="Breadcrumb">
        <InlineLink href="/admin">Cases</InlineLink>
      </nav>
      <EmptyState
        title="Case not found"
        action={<InlineLink href="/admin">Back to cases</InlineLink>}
      >
        <p>
          No case matches <span className="font-mono">{caseId}</span>. It may have been decided and
          closed, or it may be outside your scope.
        </p>
      </EmptyState>
    </div>
  );
}
