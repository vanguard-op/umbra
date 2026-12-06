"""Root-mounted well-known app association documents.

This router is mounted at the application root by ``main.create_app`` and holds
the platform association documents a native passkey ceremony needs. Android
Digital Asset Links lives here; iOS Apple App Site Association is included from
``apple_app_site_association.py`` so both share the single root mount.

Google Play Services verifies that the app package and signing certificate are
associated with the WebAuthn RP ID domain before it creates a passkey. The
values come from process configuration; a web-only deployment leaves them
unset and this route reports not found.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.gateway.apple_app_site_association import router as apple_app_site_association_router

router = APIRouter()
router.include_router(apple_app_site_association_router)


@router.get("/.well-known/assetlinks.json", include_in_schema=False)
async def assetlinks(request: Request) -> list[dict[str, object]]:
    """Serve the app association at the RP ID origin."""
    settings = request.app.state.settings
    package = settings.android_assetlink_package
    fingerprint = settings.android_assetlink_sha256
    if package is None or fingerprint is None:
        raise HTTPException(status_code=404, detail="Not found.")
    return [
        {
            "relation": [
                "delegate_permission/common.handle_all_urls",
                "delegate_permission/common.get_login_creds",
            ],
            "target": {
                "namespace": "android_app",
                "package_name": package,
                "sha256_cert_fingerprints": [fingerprint],
            },
        }
    ]
