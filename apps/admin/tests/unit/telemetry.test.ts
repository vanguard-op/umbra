import { describe, expect, it } from "vitest";

import { buildAdminEvent } from "../../lib/telemetry";

describe("console telemetry allowlist (analytics.md; C-002 sensitive fields)", () => {
  it("keeps only allowlisted properties", () => {
    expect(
      buildAdminEvent("admin_route_timing", {
        route: "/admin/reports/case-1",
        durationMs: 120,
        body: "private message",
        reason: "audit reason",
        detail: "case detail",
      }),
    ).toEqual({
      name: "admin_route_timing",
      properties: { route: "/admin/reports/case-1", durationMs: 120 },
    });
  });

  it("drops an event with no allowlisted property", () => {
    expect(buildAdminEvent("admin_client_error", { body: "private", email: "a@b.co" })).toBeNull();
  });
});
