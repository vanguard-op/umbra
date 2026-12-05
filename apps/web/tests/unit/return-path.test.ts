import { describe, expect, it } from "vitest";

import {
  DEFAULT_AUTHENTICATED_PATH,
  ageDestinationFor,
  isPendingAccountRoute,
  isSignedOutRoute,
  returnPathFor,
  sanitizeReturnPath,
} from "../../lib/auth/return-path";

describe("return path", () => {
  it("keeps an internal path and its query", () => {
    expect(sanitizeReturnPath("/threads/thread-1?tab=approval")).toBe(
      "/threads/thread-1?tab=approval",
    );
  });

  it("drops the hash because it never reaches the server", () => {
    expect(sanitizeReturnPath("/friends#pending")).toBe("/friends");
  });

  it.each([
    "https://evil.example/steal",
    "//evil.example/steal",
    "/\\evil.example",
    "javascript:alert(1)",
    "welcome",
    "",
    "/home\nSet-Cookie: session=stolen",
  ])("rejects %j", (value) => {
    expect(sanitizeReturnPath(value)).toBeNull();
  });

  it("rejects a missing value so the caller chooses the default", () => {
    expect(sanitizeReturnPath(null)).toBeNull();
    expect(sanitizeReturnPath(undefined)).toBeNull();
  });

  it("encodes the requested route into the sign-in entry point", () => {
    expect(returnPathFor("/threads/thread-1", "?tab=approval")).toBe(
      `/welcome?next=${encodeURIComponent("/threads/thread-1?tab=approval")}`,
    );
    expect(returnPathFor("/home", "")).toBe(`/welcome?next=${encodeURIComponent("/home")}`);
  });

  it("classifies the signed-out flow routes", () => {
    expect(isSignedOutRoute("/welcome")).toBe(true);
    expect(isSignedOutRoute("/age")).toBe(true);
    expect(isSignedOutRoute("/sign-up")).toBe(true);
    expect(isSignedOutRoute("/home")).toBe(false);
    expect(isSignedOutRoute("/welcome-back")).toBe(false);
  });

  it("marks Age Attestation as the one pending-account entry point", () => {
    expect(isPendingAccountRoute("/age")).toBe(true);
    expect(isPendingAccountRoute("/age/")).toBe(true);
    expect(isPendingAccountRoute("/welcome")).toBe(false);
    expect(isPendingAccountRoute("/sign-up")).toBe(false);
    expect(isPendingAccountRoute("/home")).toBe(false);
  });

  it("keeps a pending account on Age Attestation and sends a settled account Home", () => {
    expect(ageDestinationFor("pending")).toBeNull();
    expect(ageDestinationFor("active")).toBe(DEFAULT_AUTHENTICATED_PATH);
    expect(ageDestinationFor("suspended")).toBe(DEFAULT_AUTHENTICATED_PATH);
    expect(ageDestinationFor("deleted")).toBe(DEFAULT_AUTHENTICATED_PATH);
  });
});
