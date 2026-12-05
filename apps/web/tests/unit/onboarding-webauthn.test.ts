import { describe, expect, it } from "vitest";

import {
  base64urlToBytes,
  bytesToBase64url,
  passkeysAvailable,
} from "../../app/(public)/sign-up/webauthn";

describe("WebAuthn transport encoding (C-001, Screen 3)", () => {
  it("round-trips bytes through the base64url form the gateway expects", () => {
    const bytes = new Uint8Array([0, 1, 2, 250, 251, 252, 253, 254, 255]);

    const encoded = bytesToBase64url(bytes);

    expect(encoded).toBe("AAEC-vv8_f7_");
    expect(Array.from(base64urlToBytes(encoded))).toEqual(Array.from(bytes));
  });

  it("rejects a passkey flow in an environment without the credential API", () => {
    expect(passkeysAvailable()).toBe(false);
  });
});
