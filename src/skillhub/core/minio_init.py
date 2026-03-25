"""MinIO bucket initialization — ensures required buckets exist on startup."""

from __future__ import annotations

import structlog
from minio import Minio
from minio.error import S3Error

from skillhub.config import settings

logger = structlog.get_logger()

REQUIRED_BUCKETS = [settings.minio_bucket]


def get_minio_client() -> Minio:
    return Minio(
        endpoint=settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )


def ensure_buckets() -> None:
    """Create required MinIO buckets if they do not exist."""
    client = get_minio_client()
    for bucket in REQUIRED_BUCKETS:
        try:
            if not client.bucket_exists(bucket):
                client.make_bucket(bucket)
                logger.info("minio_bucket_created", bucket=bucket)
            else:
                logger.info("minio_bucket_exists", bucket=bucket)
        except S3Error as exc:
            logger.error("minio_bucket_error", bucket=bucket, error=str(exc))
            raise
