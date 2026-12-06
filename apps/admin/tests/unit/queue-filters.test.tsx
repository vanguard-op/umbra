import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { QueueFilters } from "../../components/queue/queue-filters";
import { DEFAULT_FILTERS } from "../../components/queue/params";

const push = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push }),
}));

describe("queue filters (Screen 20)", () => {
  beforeEach(() => {
    push.mockReset();
  });

  it("writes priority, status, and sort to the URL", () => {
    render(
      <QueueFilters
        filters={{ ...DEFAULT_FILTERS, status: "open" }}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "High" }));
    expect(push).toHaveBeenLastCalledWith("/admin?status=open&priority=high");

    fireEvent.change(screen.getByLabelText("Status"), {
      target: { value: "triaged" },
    });
    expect(push).toHaveBeenLastCalledWith("/admin?status=triaged");

    fireEvent.change(screen.getByLabelText("Sort"), {
      target: { value: "newest" },
    });
    expect(push).toHaveBeenLastCalledWith("/admin?status=open&sort=newest");
  });
});
