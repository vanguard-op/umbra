"""Typed worker settings read from the environment.

Every value a job needs at runtime comes from here: the shared infrastructure
URLs, the topic list, retry bounds, the safety threshold, the C-004
classification pin, the notification delivery budgets, the provider adapters,
and the analytics warehouse endpoint and sampling rate. A job module never
carries a literal period, threshold, channel, or template string
(``services/workers/AGENTS.md``).

Variable names are the deployment contract the API and local Compose already
use (``DATABASE_URL``, ``REDIS_URL``) plus the ``SAFETY_`` names the safety gate
declares, so one environment file configures both processes. Provider
credentials are ``SecretStr`` and have no default (NFR-017): a missing value
leaves a channel unconfigured in development and fails boot in production.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Process configuration for the worker service."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )

    environment: Literal["development", "test", "staging", "production"] = Field(
        default="development", validation_alias="ENVIRONMENT"
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", validation_alias="LOG_LEVEL"
    )

    database_url: str = Field(validation_alias="DATABASE_URL")
    redis_url: str = Field(validation_alias="REDIS_URL")

    # A comma-separated topic list. Startup validates that every topic has a
    # handler, so a typo fails boot instead of dropping queued jobs.
    worker_queues: str = Field(
        default=(
            "safety.check,safety.release,notifications.deliver,analytics.ingest,"
            "digests.schedule,digests.build,digests.rebuild,digests.release"
        ),
        validation_alias="WORKER_QUEUES",
    )

    # Bounded retries, then dead-letter. The consumer schedules the next attempt
    # in the queue rather than sleeping in the process.
    max_attempts: int = Field(default=5, ge=1, le=20, validation_alias="WORKER_MAX_ATTEMPTS")
    backoff_base_seconds: float = Field(
        default=2.0, ge=0, validation_alias="WORKER_BACKOFF_BASE_SECONDS"
    )
    backoff_max_seconds: float = Field(
        default=300.0, ge=0, validation_alias="WORKER_BACKOFF_MAX_SECONDS"
    )
    dead_letter_topic: str = Field(
        default="dead-letter", validation_alias="WORKER_DEAD_LETTER_TOPIC"
    )

    poll_interval_seconds: float = Field(default=0.5, gt=0, le=30)
    batch_size: int = Field(default=10, ge=1, le=500)
    effect_key_ttl_seconds: int = Field(default=86_400, ge=60)

    # C-004: the classifier is a pinned capability call. "unset" means no
    # classifier is configured, so the safety path fails closed.
    model_gateway_url: str | None = Field(
        default=None, validation_alias="SAFETY_MODEL_GATEWAY_URL"
    )
    classification_model_version: str = Field(
        default="unset",
        min_length=1,
        max_length=128,
        validation_alias="SAFETY_CLASSIFICATION_MODEL_VERSION",
    )
    classification_timeout_seconds: float = Field(
        default=5.0,
        gt=0,
        le=60,
        validation_alias="SAFETY_CLASSIFICATION_TIMEOUT_SECONDS",
    )
    risk_threshold: float = Field(
        default=0.5, ge=0, le=1, validation_alias="SAFETY_RISK_THRESHOLD"
    )

    # Notification delivery (FEAT-003, NFR-004). NFR-004 allows one second for a
    # push prompt; email may take longer because it is the fallback channel. An
    # owner with no saved preference gets push only: the in-app notice is always
    # available, and the product never silently opts an owner into email.
    notification_push_timeout_seconds: float = Field(
        default=1.0,
        gt=0,
        le=30,
        validation_alias="NOTIFICATION_PUSH_TIMEOUT_SECONDS",
    )
    notification_email_timeout_seconds: float = Field(
        default=5.0,
        gt=0,
        le=60,
        validation_alias="NOTIFICATION_EMAIL_TIMEOUT_SECONDS",
    )
    notification_default_channels: Literal["push", "email", "both", "none"] = Field(
        default="push",
        validation_alias="NOTIFICATION_DEFAULT_CHANNELS",
    )

    # Digest history (FEAT-012, NFR-042). A digest and its items stay readable
    # for 90 days and are then deleted by the retention sweep.
    digest_retention_days: int = Field(
        default=90, ge=1, le=3650, validation_alias="DIGEST_RETENTION_DAYS"
    )

    # Analytics ingestion (analytics.md governance). The warehouse endpoint is
    # required for the handler to store an event; the sample rate is the 10% the
    # taxonomy fixes for high-volume delivery events.
    analytics_warehouse_url: str | None = Field(
        default=None, validation_alias="ANALYTICS_WAREHOUSE_URL"
    )
    analytics_warehouse_timeout_seconds: float = Field(
        default=5.0,
        gt=0,
        le=60,
        validation_alias="ANALYTICS_WAREHOUSE_TIMEOUT_SECONDS",
    )
    analytics_delivery_sample_rate: float = Field(
        default=0.1,
        ge=0,
        le=1,
        validation_alias="ANALYTICS_DELIVERY_SAMPLE_RATE",
    )

    # Transactional email (FEAT-003, NFR-017). The SMTP URL carries a credential
    # and has no default; the sender address is configuration, not a secret.
    smtp_url: SecretStr | None = Field(default=None, validation_alias="SMTP_URL")
    email_from: str = Field(
        default="no-reply@umbra.app",
        min_length=3,
        max_length=320,
        validation_alias="EMAIL_FROM",
    )

    # Push (FEAT-003, NFR-004). FCM HTTP v1 delivers to Android and to iOS
    # through APNs, so one provider covers both mobile clients. The OAuth
    # client grants the Firebase messaging scope; every credential has no
    # default (NFR-017).
    fcm_project_id: str | None = Field(
        default=None, min_length=1, max_length=128, validation_alias="FCM_PROJECT_ID"
    )
    fcm_client_id: str | None = Field(
        default=None, min_length=1, max_length=256, validation_alias="FCM_CLIENT_ID"
    )
    fcm_client_secret: SecretStr | None = Field(
        default=None, validation_alias="FCM_CLIENT_SECRET"
    )
    fcm_refresh_token: SecretStr | None = Field(
        default=None, validation_alias="FCM_REFRESH_TOKEN"
    )
    fcm_token_url: str = Field(
        default="https://oauth2.googleapis.com/token",
        validation_alias="FCM_TOKEN_URL",
    )
    fcm_endpoint: str = Field(
        default="https://fcm.googleapis.com", validation_alias="FCM_ENDPOINT"
    )

    @property
    def queues(self) -> list[str]:
        """The topics this process consumes, in declared order."""
        return [topic.strip() for topic in self.worker_queues.split(",") if topic.strip()]

    @property
    def classifier_configured(self) -> bool:
        """Whether a C-004 classification call can be composed."""
        return bool(self.model_gateway_url) and self.classification_model_version != "unset"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process settings, validated once."""
    return Settings()


__all__ = ["Settings", "get_settings"]
