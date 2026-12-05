/**
 * Browser WebAuthn bridge for C-001 passkey registration and sign-in (NFR-013, Screen 3).
 *
 * The gateway returns a challenge whose binary members are base64url strings and expects the
 * credential back in the same encoding. The browser's `navigator.credentials` API works in
 * `ArrayBuffer`s, so this module is the single conversion point. It constructs the typed options
 * object explicitly rather than casting an unvalidated JSON blob.
 */

export interface PasskeyCreationOptions {
  challengeId: string;
  publicKey: Record<string, unknown>;
}

export interface PasskeyRequestOptions {
  challengeId: string;
  publicKey: Record<string, unknown>;
}

export interface RegistrationCredentialJson {
  id: string;
  rawId: string;
  type: string;
  transports: string[];
  response: {
    clientDataJSON: string;
    attestationObject: string;
  };
}

export interface AssertionCredentialJson {
  id: string;
  rawId: string;
  type: string;
  response: {
    clientDataJSON: string;
    authenticatorData: string;
    signature: string;
    userHandle?: string;
  };
}

function asRecord(value: unknown, field: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new Error(`The passkey challenge is missing ${field}.`);
  }
  return value as Record<string, unknown>;
}

function asArray(value: unknown, field: string): unknown[] {
  if (!Array.isArray(value)) {
    throw new Error(`The passkey challenge is missing ${field}.`);
  }
  return value;
}

function requireString(value: unknown, field: string): string {
  if (typeof value !== "string" || value.length === 0) {
    throw new Error(`The passkey challenge is missing ${field}.`);
  }
  return value;
}

export function base64urlToBytes(value: string): Uint8Array<ArrayBuffer> {
  const padded = value.replace(/-/gu, "+").replace(/_/gu, "/");
  const remainder = padded.length % 4;
  const completed = remainder === 0 ? padded : padded.padEnd(padded.length + (4 - remainder), "=");
  const binary = atob(completed);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return bytes;
}

export function bytesToBase64url(value: ArrayBuffer | Uint8Array): string {
  const bytes = value instanceof Uint8Array ? value : new Uint8Array(value);
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/gu, "-").replace(/\//gu, "_").replace(/=+$/u, "");
}

/** Passkeys need both the credential container and the creation call. */
export function passkeysAvailable(): boolean {
  return (
    typeof window !== "undefined" &&
    typeof window.PublicKeyCredential !== "undefined" &&
    typeof navigator.credentials?.create === "function"
  );
}

function credentialDescriptors(value: unknown): PublicKeyCredentialDescriptor[] {
  return asArray(value, "excludeCredentials").map((item) => {
    const descriptor = asRecord(item, "excludeCredentials");
    return {
      type: "public-key",
      id: base64urlToBytes(requireString(descriptor.id, "excludeCredentials.id")),
    };
  });
}

function algorithmParameters(value: unknown): PublicKeyCredentialParameters[] {
  return asArray(value, "pubKeyCredParams").map((item) => {
    const parameter = asRecord(item, "pubKeyCredParams");
    const alg = parameter.alg;
    if (typeof alg !== "number") {
      throw new Error("The passkey challenge carries an invalid algorithm.");
    }
    return { type: "public-key", alg };
  });
}

function creationOptions(publicKey: Record<string, unknown>): PublicKeyCredentialCreationOptions {
  const rp = asRecord(publicKey.rp, "rp");
  const user = asRecord(publicKey.user, "user");

  return {
    challenge: base64urlToBytes(requireString(publicKey.challenge, "challenge")),
    rp: {
      name: requireString(rp.name, "rp.name"),
      id: requireString(rp.id, "rp.id"),
    },
    user: {
      id: base64urlToBytes(requireString(user.id, "user.id")),
      name: requireString(user.name, "user.name"),
      displayName: requireString(user.displayName, "user.displayName"),
    },
    pubKeyCredParams: algorithmParameters(publicKey.pubKeyCredParams),
    timeout: typeof publicKey.timeout === "number" ? publicKey.timeout : undefined,
    attestation: "none",
    authenticatorSelection: {
      residentKey: "required",
      userVerification: "preferred",
    },
    excludeCredentials: credentialDescriptors(publicKey.excludeCredentials ?? []),
  };
}

function requestOptions(publicKey: Record<string, unknown>): PublicKeyCredentialRequestOptions {
  return {
    challenge: base64urlToBytes(requireString(publicKey.challenge, "challenge")),
    rpId: requireString(publicKey.rpId, "rpId"),
    timeout: typeof publicKey.timeout === "number" ? publicKey.timeout : undefined,
    userVerification: "preferred",
    allowCredentials: credentialDescriptors(publicKey.allowCredentials ?? []),
  };
}

function isPublicKeyCredential(credential: Credential): credential is PublicKeyCredential {
  return credential.type === "public-key" && "rawId" in credential && "response" in credential;
}

function isAttestationResponse(
  response: AuthenticatorResponse,
): response is AuthenticatorAttestationResponse {
  return "attestationObject" in response;
}

function isAssertionResponse(
  response: AuthenticatorResponse,
): response is AuthenticatorAssertionResponse {
  return "authenticatorData" in response;
}

/** Creates a passkey and returns the C-001 credential envelope. */
export async function createPasskey(
  publicKey: Record<string, unknown>,
): Promise<RegistrationCredentialJson> {
  const credential = await navigator.credentials.create({ publicKey: creationOptions(publicKey) });
  if (credential === null || !isPublicKeyCredential(credential)) {
    throw new Error("The browser did not create a passkey.");
  }

  const response = credential.response;
  if (!isAttestationResponse(response)) {
    throw new Error("The browser returned an unexpected credential.");
  }

  return {
    id: credential.id,
    rawId: bytesToBase64url(credential.rawId),
    type: credential.type,
    transports: response.getTransports(),
    response: {
      clientDataJSON: bytesToBase64url(response.clientDataJSON),
      attestationObject: bytesToBase64url(response.attestationObject),
    },
  };
}

/** Reads an existing passkey and returns the C-001 assertion envelope. */
export async function getAssertion(
  publicKey: Record<string, unknown>,
): Promise<AssertionCredentialJson> {
  const credential = await navigator.credentials.get({ publicKey: requestOptions(publicKey) });
  if (credential === null || !isPublicKeyCredential(credential)) {
    throw new Error("The browser did not return a passkey.");
  }

  const response = credential.response;
  if (!isAssertionResponse(response)) {
    throw new Error("The browser returned an unexpected credential.");
  }

  return {
    id: credential.id,
    rawId: bytesToBase64url(credential.rawId),
    type: credential.type,
    response: {
      clientDataJSON: bytesToBase64url(response.clientDataJSON),
      authenticatorData: bytesToBase64url(response.authenticatorData),
      signature: bytesToBase64url(response.signature),
      ...(response.userHandle === null
        ? {}
        : { userHandle: bytesToBase64url(response.userHandle) }),
    },
  };
}
