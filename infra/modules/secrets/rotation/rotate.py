"""Secrets Manager rotation for Umbra managed secrets (NFR-017).

The function supports two rotation modes, selected by the `UmbraRotationMode`
tag on the secret:

- `generated`: the platform replaces the value with 48 bytes of URL-safe
  randomness. Used for the JWT signing key.
- `webhook`: a service that owns the provider credential is called at
  `ROTATION_WEBHOOK_URL` with the secret identifier and a client request token
  and returns `{"secretString": "..."}`. Used for Google, Microsoft, Stripe,
  SMTP, FCM, model-provider, and age-assurance credentials.

No secret value is logged, returned in the event, or written outside Secrets
Manager.
"""

from __future__ import annotations

import json
import logging
import os
import secrets
import urllib.request

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.session import Session

LOGGER = logging.getLogger()
LOGGER.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

_CLIENT = boto3.client("secretsmanager")


def _metadata(secret_id: str) -> dict:
    return _CLIENT.describe_secret(SecretId=secret_id)


def _rotation_mode(secret_id: str) -> str:
    tags = {tag["Key"]: tag["Value"] for tag in _metadata(secret_id).get("Tags", [])}
    return tags.get("UmbraRotationMode", "generated")


def _current_version(metadata: dict) -> str | None:
    for version_id, stages in metadata.get("VersionIdsToStages", {}).items():
        if "AWSCURRENT" in stages:
            return version_id
    return None


def _pending_exists(secret_id: str, token: str) -> bool:
    try:
        _CLIENT.get_secret_value(
            SecretId=secret_id,
            VersionId=token,
            VersionStage="AWSPENDING",
        )
        return True
    except _CLIENT.exceptions.ResourceNotFoundException:
        return False


def _webhook_value(secret_id: str, token: str) -> str:
    url = os.environ.get("ROTATION_WEBHOOK_URL", "").strip()
    if not url:
        raise RuntimeError(
            "ROTATION_WEBHOOK_URL is not configured for a webhook-rotated secret"
        )

    body = json.dumps(
        {"secretId": secret_id, "clientRequestToken": token}
    ).encode("utf-8")
    # The webhook is an IAM-protected internal endpoint. SigV4 binds the call
    # to the rotation role, so a public caller cannot ask a service to mint a
    # fresh provider credential.
    aws_request = AWSRequest(
        method="POST",
        url=url,
        data=body,
        headers={"Content-Type": "application/json"},
    )
    credentials = Session().get_credentials().get_frozen_credentials()
    SigV4Auth(credentials, "execute-api", os.environ["AWS_REGION"]).add_auth(
        aws_request
    )
    request = urllib.request.Request(
        url,
        data=body,
        headers=dict(aws_request.headers),
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        payload = json.loads(response.read().decode("utf-8"))

    value = payload.get("secretString")
    if not isinstance(value, str) or len(value) < 16:
        raise ValueError("rotation webhook returned no usable secretString")
    return value


def _create_secret(secret_id: str, token: str) -> None:
    if _pending_exists(secret_id, token):
        return

    if _rotation_mode(secret_id) == "webhook":
        new_value = _webhook_value(secret_id, token)
    else:
        new_value = secrets.token_urlsafe(48)

    _CLIENT.put_secret_value(
        SecretId=secret_id,
        ClientRequestToken=token,
        SecretString=new_value,
        VersionStages=["AWSPENDING"],
    )


def _test_secret(secret_id: str) -> None:
    value = _CLIENT.get_secret_value(
        SecretId=secret_id,
        VersionStage="AWSPENDING",
    )["SecretString"]
    if len(value) < 16:
        raise ValueError("the pending secret is shorter than 16 characters")


def _finish_secret(secret_id: str, token: str) -> None:
    current_version = _current_version(_metadata(secret_id))
    _CLIENT.update_secret_version_stage(
        SecretId=secret_id,
        VersionStage="AWSCURRENT",
        MoveToVersionId=token,
        RemoveFromVersionId=current_version,
    )


def handler(event: dict, _context: object) -> None:
    secret_id = event["SecretId"]
    token = event["ClientRequestToken"]
    step = event["Step"]

    if step == "createSecret":
        _create_secret(secret_id, token)
    elif step == "setSecret":
        # The new value is already effective in Secrets Manager. Services read
        # the AWSCURRENT version on their next request.
        return
    elif step == "testSecret":
        _test_secret(secret_id)
    elif step == "finishSecret":
        _finish_secret(secret_id, token)
    else:
        raise ValueError(f"unsupported rotation step: {step}")

    LOGGER.info("rotation step completed: step=%s secret=%s", step, secret_id)
