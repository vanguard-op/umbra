import { describe, expect, it } from "vitest";

import {
  formatDate,
  initials,
  isExpired,
  isValidEmail,
  newIdempotencyKey,
} from "../../app/(owner)/friends/format";

describe("initials", () => {
  it("takes up to two initial letters", () => {
    expect(initials("Dana Whitfield")).toBe("DW");
    expect(initials("ravi")).toBe("R");
    expect(initials("  ")).toBe("?");
  });
});

describe("formatDate", () => {
  it("shows the year only when it differs from the reference year", () => {
    const now = new Date("2026-12-05T12:00:00.000Z");
    expect(formatDate("2026-12-08T10:00:00.000Z", "en-US", now)).toBe("Dec 8");
    expect(formatDate("2027-01-08T10:00:00.000Z", "en-US", now)).toBe("Jan 8, 2027");
  });

  it("returns an empty label for an unparseable value", () => {
    expect(formatDate("not-a-date", "en-US")).toBe("");
  });
});

describe("isExpired", () => {
  it("expires at or after the expiry instant", () => {
    const now = new Date("2026-12-05T12:00:00.000Z");
    expect(isExpired("2026-12-05T12:00:00.000Z", now)).toBe(true);
    expect(isExpired("2026-12-05T11:59:59.000Z", now)).toBe(true);
    expect(isExpired("2026-12-05T12:00:01.000Z", now)).toBe(false);
    expect(isExpired("not-a-date", now)).toBe(false);
  });
});

describe("isValidEmail", () => {
  it("accepts a normal address and rejects malformed ones", () => {
    expect(isValidEmail("friend@example.com")).toBe(true);
    expect(isValidEmail(" friend@example.com ")).toBe(true);
    expect(isValidEmail("friend@example")).toBe(false);
    expect(isValidEmail("not-an-email")).toBe(false);
    expect(isValidEmail("")).toBe(false);
  });
});

describe("newIdempotencyKey", () => {
  it("returns a non-empty key for each submission", () => {
    const first = newIdempotencyKey();
    const second = newIdempotencyKey();
    expect(first.length).toBeGreaterThan(0);
    expect(second.length).toBeGreaterThan(0);
  });
});
