"""Accounts, passkeys, sessions, and age attestation (FEAT-001, C-001).

The module owns the owner account surface: the adult attestation that precedes an
account, passkey and one-time-code authentication, bearer sessions, the owner's
profile and photo, and the default policy a new account receives. It binds the
``/v1/auth/*`` and ``/v1/users/me*`` paths of C-001 to the service layer.

Storage notes that the specification leaves to the implementation:

* Access sessions, refresh credentials, WebAuthn challenges, age-attestation
  tokens, and one-time email codes are short-lived operational records in the
  session cache (``architecture.md``: Session cache).
* WebAuthn credential records hold an account's passkey public key. C-001 and
  ``schema.md`` declare no credential entity, so the directory lives in the
  session cache until the schema spine gains one. The record is what an assertion
  is verified against; it is never exposed by an API.
"""
