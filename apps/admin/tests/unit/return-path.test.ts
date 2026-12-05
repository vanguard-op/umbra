import { describe, expect, it } from "vitest";

import {
  adminSignInPathFor,
  sanitizeAdminReturnPath,
} from "../../lib/server/return-path";

describe("staff return paths (Global Flow: Authentication gate)", () => {
  it("accepts an internal path and query", () => {
    expect(sanitizeAdminReturnPath("/admin/reports/case-1?tab=thread")).toBe(
      "/admin/reports/case-1?tab=thread",
    );
  });

  it("rejects external, protocol-relative, and control-character targets", () => {
    expect(sanitizeAdminReturnPath("https://evil.example")).toBeNull();
    expect(sanitizeAdminReturnPath("//evil.example")).toBeNull();
    expect(sanitizeAdminReturnPath("/\\evil")).toBeNull();
    expect(sanitizeAdminReturnPath("/admin/\u0000")).toBeNull();
    expect(sanitizeAdminReturnPath("")).toBeNull();
  });

  it("never sends the reviewer back to sign-in", () => {
    expect(sanitizeAdminReturnPath("/admin/sign-in")).toBeNull();
  });

  it("preserves the case route and marks an expired session", () => {
    expect(adminSignInPathFor("/admin/reports/case-1", "", true)).toBe(
      "/admin/sign-in?next=%2Fadmin%2Freports%2Fcase-1&expired=1",
    );
  });
});
