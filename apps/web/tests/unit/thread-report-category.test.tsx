/**
 * Screen 8 report classes: a system `safety` case is labelled, while the filer picker stays limited
 * to the classes a person may choose (FEAT-010, FEAT-011, C-001).
 */
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ReportDialog } from "../../app/(owner)/threads/[threadId]/thread-dialogs";
import { reportCategoryLabel } from "../../app/(owner)/threads/[threadId]/thread-format";
import { isReportCategory } from "../../app/(owner)/threads/[threadId]/thread-types";

const USER_CATEGORIES = [
  "harassment",
  "impersonation",
  "sexual",
  "self_harm",
  "spam",
  "privacy",
] as const;

describe("report categories", () => {
  it("labels a system safety case", () => {
    expect(reportCategoryLabel("safety")).toBe("Safety review");
  });

  it("rejects safety as a filer category", () => {
    expect(isReportCategory("safety")).toBe(false);
  });

  it("offers only the six user categories in the picker", () => {
    render(
      <ReportDialog
        open
        stage="editing"
        category="harassment"
        detail=""
        error={null}
        onCategoryChange={vi.fn()}
        onDetailChange={vi.fn()}
        onSubmit={vi.fn()}
        onClose={vi.fn()}
      />,
    );

    const picker = screen.getByLabelText(/What is the problem/);
    const options = within(picker).getAllByRole("option");
    expect(options.map((option) => (option as HTMLOptionElement).value)).toEqual([
      ...USER_CATEGORIES,
    ]);
  });
});
