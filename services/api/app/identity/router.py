"""HTTP surface for accounts, passkeys, sessions, and the owner profile (C-001).

Routes validate their payload at the boundary, delegate every decision to
``IdentityService``, and return the response model the contract declares. Public
routes are throttled per address before any lookup; owner routes require the
``user`` role from a resolved bearer session.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Path, Query, UploadFile
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials

from app.gateway.principal import Principal, bearer_scheme, require_roles
from app.identity.dependencies import IdentityServiceDep, OptionalPrincipalDep
from app.identity.rate_limit import public_rate_limit
from app.identity.schemas import (
    AgeAttestation,
    AgeAttestationRequest,
    AuthChallenge,
    EmailCodeRequest,
    EmailCodeSessionRequest,
    PasskeyCredentialPage,
    RefreshRequest,
    RegistrationOptionsRequest,
    RegistrationRequest,
    Session,
    SessionRequest,
    SignInOptionsRequest,
    UpdateCurrentUserRequest,
    UserRead,
)
from app.identity.service import MAX_PHOTO_BYTES
from app.persistence.models.enums import UserRole

router = APIRouter(tags=["Auth"])

_owner = require_roles(UserRole.USER)

# The limits are operational; the specification names no universal budget, so each
# public route is counted separately and generously enough for a retrying client.
_age_limit = public_rate_limit("age-attestations", limit=10, window_seconds=60)
_options_limit = public_rate_limit("auth-options", limit=20, window_seconds=60)
_registration_limit = public_rate_limit("registrations", limit=10, window_seconds=60)
_session_limit = public_rate_limit("sessions", limit=10, window_seconds=60)
_email_code_limit = public_rate_limit("email-codes", limit=5, window_seconds=60)
_email_session_limit = public_rate_limit("email-code-sessions", limit=10, window_seconds=60)
_refresh_limit = public_rate_limit("refresh", limit=20, window_seconds=60)


@router.post(
    "/auth/age-attestations",
    operation_id="createAgeAttestation",
    response_model=AgeAttestation,
    status_code=201,
    dependencies=[Depends(_age_limit)],
)
async def create_age_attestation(
    payload: AgeAttestationRequest,
    service: IdentityServiceDep,
    principal: OptionalPrincipalDep,
) -> AgeAttestation:
    """Record an adult statement and return the single-use registration token.

    A signed-in pending account records the attestation here and becomes active
    in the same session (FEAT-001, Screen 2).
    """
    return await service.create_age_attestation(
        is_adult=payload.is_adult, principal=principal
    )


@router.post(
    "/auth/registration-options",
    operation_id="createRegistrationOptions",
    response_model=AuthChallenge,
    dependencies=[Depends(_options_limit)],
)
async def create_registration_options(
    payload: RegistrationOptionsRequest,
    service: IdentityServiceDep,
) -> AuthChallenge:
    """Return a WebAuthn creation challenge for the address."""
    challenge = await service.registration_options(email=payload.email)
    return AuthChallenge(
        challenge_id=challenge.challenge_id,
        public_key=challenge.public_key,
        expires_at=challenge.expires_at,
    )


@router.post(
    "/auth/registrations",
    operation_id="registerAccount",
    response_model=Session,
    response_model_exclude_none=True,
    status_code=201,
    dependencies=[Depends(_registration_limit)],
)
async def register_account(
    payload: RegistrationRequest,
    service: IdentityServiceDep,
) -> Session:
    """Create the account, its shadow, and its default policy, then sign in."""
    return await service.register(
        email=payload.email,
        attestation_token=payload.attestation_token,
        challenge_id=payload.challenge_id,
        credential=payload.credential,
        time_zone=payload.time_zone,
    )


@router.post(
    "/auth/sign-in-options",
    operation_id="createSignInOptions",
    response_model=AuthChallenge,
    dependencies=[Depends(_options_limit)],
)
async def create_sign_in_options(
    payload: SignInOptionsRequest,
    service: IdentityServiceDep,
) -> AuthChallenge:
    """Return a WebAuthn assertion challenge without revealing account existence."""
    challenge = await service.sign_in_options(email=payload.email)
    return AuthChallenge(
        challenge_id=challenge.challenge_id,
        public_key=challenge.public_key,
        expires_at=challenge.expires_at,
    )


@router.post(
    "/auth/sessions",
    operation_id="createSession",
    response_model=Session,
    response_model_exclude_none=True,
    status_code=201,
    dependencies=[Depends(_session_limit)],
)
async def create_session(
    payload: SessionRequest,
    service: IdentityServiceDep,
) -> Session:
    """Exchange a passkey assertion for a bearer session."""
    return await service.create_session(
        challenge_id=payload.challenge_id, credential=payload.credential
    )


@router.post(
    "/auth/email-codes",
    operation_id="sendEmailCode",
    status_code=202,
    dependencies=[Depends(_email_code_limit)],
)
async def send_email_code(
    payload: EmailCodeRequest,
    service: IdentityServiceDep,
) -> Response:
    """Send a one-time code without revealing whether the address has an account."""
    await service.send_email_code(email=payload.email, purpose=payload.purpose)
    return Response(status_code=202)


@router.post(
    "/auth/email-code-sessions",
    operation_id="createEmailCodeSession",
    response_model=Session,
    response_model_exclude_none=True,
    status_code=201,
    dependencies=[Depends(_email_session_limit)],
)
async def create_email_code_session(
    payload: EmailCodeSessionRequest,
    service: IdentityServiceDep,
) -> Session:
    """Finish sign-in or registration with a one-time code."""
    return await service.create_email_code_session(
        email=payload.email,
        code=payload.code,
        attestation_token=payload.attestation_token,
    )


@router.post(
    "/auth/refresh",
    operation_id="refreshSession",
    response_model=Session,
    response_model_exclude_none=True,
    dependencies=[Depends(_refresh_limit)],
)
async def refresh_session(
    payload: RefreshRequest,
    service: IdentityServiceDep,
) -> Session:
    """Rotate the refresh credential and return a new bearer session."""
    return await service.refresh(refresh_token=payload.refresh_token)


@router.post(
    "/auth/sign-out",
    operation_id="signOut",
    status_code=204,
)
async def sign_out(
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> Response:
    """Revoke the current access session and its refresh credential."""
    if credentials is None:  # pragma: no cover - the principal dependency rejects this
        return Response(status_code=401)
    await service.sign_out(access_token=credentials.credentials, principal=principal)
    return Response(status_code=204)


# -- Owner profile ---------------------------------------------------------


@router.get(
    "/users/me",
    operation_id="getCurrentUser",
    response_model=UserRead,
    response_model_exclude_none=True,
)
async def get_current_user(
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
) -> UserRead:
    """Return the signed-in owner's profile."""
    user = await service.get_me(user_id=principal.userId)
    return UserRead.model_validate(user)


@router.patch(
    "/users/me",
    operation_id="updateCurrentUser",
    response_model=UserRead,
    response_model_exclude_none=True,
)
async def update_current_user(
    payload: UpdateCurrentUserRequest,
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
) -> UserRead:
    """Update the display name, locale, or time zone; email, role, and status stay server-owned."""
    user = await service.update_me(
        user_id=principal.userId,
        session_id=principal.sessionId,
        display_name=payload.display_name,
        locale=payload.locale,
        time_zone=payload.time_zone,
    )
    return UserRead.model_validate(user)


@router.delete(
    "/users/me",
    operation_id="deleteCurrentUser",
    response_model=UserRead,
    response_model_exclude_none=True,
    status_code=202,
)
async def delete_current_user(
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
) -> UserRead:
    """Accept deletion, record its removal window, and end the account's use.

    The owner projection carries the scheduled date so the pending-deletion
    notice reads it before the session ends (C-001 revision 20, Screen 24).
    """
    user = await service.delete_me(user_id=principal.userId)
    return UserRead.model_validate(user)


@router.get(
    "/users/me/photo",
    operation_id="getCurrentUserPhoto",
    response_class=Response,
    responses={
        200: {
            "description": "The owner's profile photo bytes in the stored image type.",
            "content": {
                "image/jpeg": {"schema": {"type": "string", "format": "binary"}},
                "image/png": {"schema": {"type": "string", "format": "binary"}},
                "image/webp": {"schema": {"type": "string", "format": "binary"}},
            },
        },
        401: {"description": "Missing, expired, or invalid access token."},
        403: {"description": "Ownership, consent, or role boundary."},
        404: {"description": "The owner has no profile photo."},
        429: {"description": "Rate limit exceeded, with Retry-After."},
        500: {"description": "Unexpected server condition."},
    },
)
async def get_current_user_photo(
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
) -> Response:
    """Serve the owner's stored photo with its image content type (NFR-038)."""
    data, media_type = await service.read_photo(user_id=principal.userId)
    return Response(content=data, media_type=media_type)


@router.post(
    "/users/me/photo",
    operation_id="uploadCurrentUserPhoto",
    response_model=UserRead,
    response_model_exclude_none=True,
    status_code=201,
)
async def upload_current_user_photo(
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
    photo: Annotated[UploadFile, File()],
) -> UserRead:
    """Store the owner's first profile photo."""
    data = await photo.read(MAX_PHOTO_BYTES + 1)
    await photo.close()
    user = await service.upload_photo(
        user_id=principal.userId,
        data=data,
        content_type=photo.content_type,
        replace=False,
    )
    return UserRead.model_validate(user)


@router.put(
    "/users/me/photo",
    operation_id="replaceCurrentUserPhoto",
    response_model=UserRead,
    response_model_exclude_none=True,
)
async def replace_current_user_photo(
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
    photo: Annotated[UploadFile, File()],
) -> UserRead:
    """Replace an existing profile photo and remove the previous object."""
    data = await photo.read(MAX_PHOTO_BYTES + 1)
    await photo.close()
    user = await service.upload_photo(
        user_id=principal.userId,
        data=data,
        content_type=photo.content_type,
        replace=True,
    )
    return UserRead.model_validate(user)


@router.delete(
    "/users/me/photo",
    operation_id="removeCurrentUserPhoto",
    status_code=204,
)
async def remove_current_user_photo(
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
) -> Response:
    """Remove the profile photo; removing one that is absent is a no-op."""
    await service.remove_photo(user_id=principal.userId)
    return Response(status_code=204)


# -- Registered devices ----------------------------------------------------


@router.get(
    "/users/me/passkeys",
    response_model=PasskeyCredentialPage,
    operation_id="listPasskeys",
)
async def list_passkeys(
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> PasskeyCredentialPage:
    """List the owner's registered passkeys and their last-used time (NFR-019)."""
    return await service.list_passkeys(
        user_id=principal.userId, cursor=cursor, limit=limit
    )


@router.delete(
    "/users/me/passkeys/{passkeyId}",
    status_code=204,
    operation_id="removePasskey",
)
async def remove_passkey(
    passkey_id: Annotated[str, Path(alias="passkeyId")],
    principal: Annotated[Principal, Depends(_owner)],
    service: IdentityServiceDep,
) -> Response:
    """Revoke one registered passkey; another owner's id is reported as absent."""
    await service.remove_passkey(user_id=principal.userId, passkey_id=passkey_id)
    return Response(status_code=204)
