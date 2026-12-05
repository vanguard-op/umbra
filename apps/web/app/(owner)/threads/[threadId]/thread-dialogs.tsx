/**
 * Dialogs for Screen 8: report, withdraw consent, and takeover (FEAT-010, FEAT-004).
 *
 * Each dialog validates locally, shows progress, blocks a second submission, and reports a typed
 * failure inline. Dismissing a dialog changes nothing; withdrawal and takeover run only on confirm.
 */
import {
  Alert,
  Button,
  Dialog,
  SelectField,
  TextAreaField,
} from "../../../../components/primitives";

import { threadCopy } from "./thread-copy";
import { reportCategoryLabel } from "./thread-format";
import type { UserReportCategory } from "./thread-types";
import { isReportCategory } from "./thread-types";

const REPORT_CATEGORY_OPTIONS: readonly UserReportCategory[] = [
  "harassment",
  "impersonation",
  "sexual",
  "self_harm",
  "spam",
  "privacy",
];

export type ReportStage = "editing" | "submitting" | "submitted";

export interface ReportDialogProps {
  open: boolean;
  stage: ReportStage;
  category: UserReportCategory;
  detail: string;
  error: string | null;
  onCategoryChange: (category: UserReportCategory) => void;
  onDetailChange: (detail: string) => void;
  onSubmit: () => void;
  onClose: () => void;
}

export function ReportDialog({
  open,
  stage,
  category,
  detail,
  error,
  onCategoryChange,
  onDetailChange,
  onSubmit,
  onClose,
}: ReportDialogProps) {
  const busy = stage === "submitting";
  const submitted = stage === "submitted";

  return (
    <Dialog
      open={open}
      onClose={() => {
        if (!busy) onClose();
      }}
      title={threadCopy.report.title}
      footer={
        submitted ? (
          <Button onClick={onClose}>{threadCopy.report.close}</Button>
        ) : (
          <>
            <Button variant="ghost" onClick={onClose} disabled={busy}>
              {threadCopy.report.cancel}
            </Button>
            <Button type="submit" form="thread-report-form" loading={busy} disabled={busy}>
              {threadCopy.report.submit}
            </Button>
          </>
        )
      }
    >
      {submitted ? (
        <Alert tone="success" title={threadCopy.report.submitted}>
          <p>{threadCopy.report.submittedNote}</p>
        </Alert>
      ) : (
        <form
          id="thread-report-form"
          className="flex flex-col gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            if (!busy) onSubmit();
          }}
        >
          <p>{threadCopy.report.intro}</p>
          <SelectField
            label={threadCopy.report.category}
            value={category}
            onChange={(event) => {
              if (isReportCategory(event.target.value)) onCategoryChange(event.target.value);
            }}
            disabled={busy}
            required
          >
            {REPORT_CATEGORY_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {reportCategoryLabel(option)}
              </option>
            ))}
          </SelectField>
          <TextAreaField
            label={threadCopy.report.detail}
            hint={threadCopy.report.detailHint}
            placeholder={threadCopy.report.detailPlaceholder}
            value={detail}
            onChange={(event) => onDetailChange(event.target.value)}
            maxLength={2000}
            disabled={busy}
            required
          />
          {error === null ? null : (
            <Alert tone="danger" title={threadCopy.actions.generic}>
              <p>{error}</p>
            </Alert>
          )}
        </form>
      )}
    </Dialog>
  );
}

export interface WithdrawDialogProps {
  open: boolean;
  busy: boolean;
  error: string | null;
  onConfirm: () => void;
  onClose: () => void;
}

export function WithdrawDialog({
  open,
  busy,
  error,
  onConfirm,
  onClose,
}: WithdrawDialogProps) {
  return (
    <Dialog
      open={open}
      onClose={() => {
        if (!busy) onClose();
      }}
      title={threadCopy.withdraw.title}
      footer={
        <>
          <Button variant="ghost" onClick={onClose} disabled={busy}>
            {threadCopy.withdraw.cancel}
          </Button>
          <Button variant="destructive" loading={busy} disabled={busy} onClick={onConfirm}>
            {threadCopy.withdraw.confirm}
          </Button>
        </>
      }
    >
      <p>{threadCopy.withdraw.body}</p>
      {error === null ? null : (
        <div className="mt-3">
          <Alert tone="danger" title={threadCopy.actions.generic}>
            <p>{error}</p>
          </Alert>
        </div>
      )}
    </Dialog>
  );
}

export interface TakeoverDialogProps {
  open: boolean;
  busy: boolean;
  error: string | null;
  onConfirm: () => void;
  onClose: () => void;
}

export function TakeoverDialog({
  open,
  busy,
  error,
  onConfirm,
  onClose,
}: TakeoverDialogProps) {
  return (
    <Dialog
      open={open}
      onClose={() => {
        if (!busy) onClose();
      }}
      title={threadCopy.takeover.title}
      footer={
        <>
          <Button variant="ghost" onClick={onClose} disabled={busy}>
            {threadCopy.takeover.cancel}
          </Button>
          <Button loading={busy} disabled={busy} onClick={onConfirm}>
            {threadCopy.takeover.confirm}
          </Button>
        </>
      }
    >
      <p>{threadCopy.takeover.body}</p>
      {error === null ? null : (
        <div className="mt-3">
          <Alert tone="danger" title={threadCopy.actions.generic}>
            <p>{error}</p>
          </Alert>
        </div>
      )}
    </Dialog>
  );
}
