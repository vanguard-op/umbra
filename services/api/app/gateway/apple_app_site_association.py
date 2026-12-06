"""iOS associated-domain association for native passkeys (FEAT-001, NFR-013).

iOS verifies that the WebAuthn relying-party domain authorises the app before
it creates or asserts a credential, by reading the Apple App Site Association
document from that origin. The app carries the matching ``webcredentials``
entitlement, and the two must name the same host. The app identifier is the
signing team and bundle, supplied by deployment configuration because the team
belongs to the signing account; a web-only deployment leaves it unset and this
route reports not found.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter()


class WebCredentialsAssociation(BaseModel):
    """The app identifiers allowed to use the domain for passkeys."""

    apps: list[str]


class AppleAppSiteAssociation(BaseModel):
    """The document iOS reads to associate the app with the relying party."""

    webcredentials: WebCredentialsAssociation


@router.get(
    "/.well-known/apple-app-site-association",
    response_model=AppleAppSiteAssociation,
    include_in_schema=False,
)
async def apple_app_site_association(request: Request) -> AppleAppSiteAssociation:
    """Serve the app association at the relying-party origin."""
    settings = request.app.state.settings
    app_identifier = settings.apple_app_identifier
    if app_identifier is None:
        raise HTTPException(status_code=404, detail="Not found.")
    return AppleAppSiteAssociation(
        webcredentials=WebCredentialsAssociation(apps=[app_identifier])
    )
