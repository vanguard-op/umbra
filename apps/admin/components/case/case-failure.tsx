import { Alert, InlineLink } from "../ui";

export interface CaseFailureProps {
  caseId: string;
  title: string;
  body: string;
  /** A transient failure offers retry; a role boundary does not. */
  retry?: boolean;
}

/** Declared case-load error state: an inline explanation with a retry. */
export function CaseFailure({ caseId, title, body, retry = true }: CaseFailureProps) {
  return (
    <div className="flex flex-col gap-6">
      <nav aria-label="Breadcrumb">
        <InlineLink href="/admin">Cases</InlineLink>
      </nav>
      <Alert
        tone="danger"
        title={title}
        {...(retry
          ? { action: <InlineLink href={`/admin/reports/${caseId}`}>Try again</InlineLink> }
          : {})}
      >
        {body}
      </Alert>
    </div>
  );
}
