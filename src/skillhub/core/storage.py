"""MinIO object storage adapter for skill packages."""

from __future__ import annotations

import io
from datetime import timedelta

import structlog
from minio import Minio

from skillhub.core.exceptions import StorageError
from skillhub.pkg.infrastructure.tar_utils import compute_sha256

logger = structlog.get_logger()


class StorageAdapter:
    def __init__(self, client: Minio, bucket: str, *, public_client: Minio | None = None) -> None:
        self._client = client
        self._bucket = bucket
        self._public_client = public_client

    def upload_skill_package(
        self, name: str, version: str, data: bytes
    ) -> tuple[str, str, int]:
        """Upload a skill package to MinIO.

        Returns (s3_key, sha256, file_size).
        """
        s3_key = f"skills/{name}/{version}/{name}-{version}.tar.gz"
        sha256 = compute_sha256(data)
        try:
            self._client.put_object(
                self._bucket,
                s3_key,
                io.BytesIO(data),
                len(data),
                content_type="application/gzip",
            )
            logger.info("storage_upload_ok", s3_key=s3_key, size=len(data))
        except Exception as exc:
            logger.error("storage_upload_fail", s3_key=s3_key, error=str(exc))
            raise StorageError(f"Failed to upload {s3_key}: {exc}") from exc
        return s3_key, sha256, len(data)

    def get_download_url(
        self, s3_key: str, expires: timedelta | None = None
    ) -> str:
        if expires is None:
            expires = timedelta(hours=1)
        signer = self._public_client or self._client
        return signer.presigned_get_object(
            self._bucket, s3_key, expires=expires
        )
