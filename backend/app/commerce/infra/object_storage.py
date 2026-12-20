"""Object & media storage abstraction (local dev + S3-compatible / MinIO production)."""

from __future__ import annotations

import hashlib
import hmac
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ALLOWED_IMAGE_MIMES = frozenset({"image/jpeg", "image/png", "image/webp"})
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


class StorageValidationError(ValueError):
    """Raised when uploaded media violates MIME, size, or ownership rules."""


@dataclass(frozen=True)
class StoredObjectRef:
    storage_backend: str
    object_key: str
    mime_type: str
    size_bytes: int
    is_private: bool


class ObjectStorageService:
    """Unified media storage supporting local disk and S3-compatible / MinIO buckets."""

    def __init__(
        self,
        *,
        backend: str | None = None,
        local_root: Path | None = None,
        s3_bucket: str | None = None,
        s3_endpoint_url: str | None = None,
        s3_region: str | None = None,
        s3_access_key_id: str | None = None,
        s3_secret_access_key: str | None = None,
        signing_secret: str | None = None,
    ) -> None:
        self.backend = (
            backend or os.getenv("OBJECT_STORAGE_BACKEND", "local")
        ).strip().lower()
        self.local_root = local_root or (
            Path(__file__).resolve().parents[3] / "uploads"
        )
        self.s3_bucket = (
            s3_bucket or os.getenv("S3_BUCKET_NAME", "")
        ).strip()
        self.s3_endpoint_url = (
            s3_endpoint_url
            if s3_endpoint_url is not None
            else os.getenv("S3_ENDPOINT_URL", "")
        ).strip() or None
        self.s3_region = (
            s3_region or os.getenv("S3_REGION", "ap-south-1")
        ).strip()
        self.s3_access_key_id = (
            s3_access_key_id
            if s3_access_key_id is not None
            else os.getenv("S3_ACCESS_KEY_ID", "")
        ).strip() or None
        self.s3_secret_access_key = (
            s3_secret_access_key
            if s3_secret_access_key is not None
            else os.getenv("S3_SECRET_ACCESS_KEY", "")
        ).strip() or None
        self.signing_secret = (
            signing_secret or os.getenv("JWT_SECRET_KEY", "dev-signing-secret")
        ).encode("utf-8")
        self._s3_client: Any = None

    def _get_s3_client(self) -> Any:
        if self._s3_client is not None:
            return self._s3_client
        import boto3  # type: ignore[import-not-found]
        from botocore.config import Config  # type: ignore[import-not-found]

        kwargs: dict[str, Any] = {
            "region_name": self.s3_region,
            "config": Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        }
        if self.s3_endpoint_url:
            kwargs["endpoint_url"] = self.s3_endpoint_url
        if self.s3_access_key_id and self.s3_secret_access_key:
            kwargs["aws_access_key_id"] = self.s3_access_key_id
            kwargs["aws_secret_access_key"] = self.s3_secret_access_key
        self._s3_client = boto3.client("s3", **kwargs)
        return self._s3_client

    def ensure_bucket_exists(self) -> bool:
        """Idempotently verify or create the configured S3/MinIO bucket."""
        if self.backend != "s3":
            self.local_root.mkdir(parents=True, exist_ok=True)
            return True
        if not self.s3_bucket:
            raise StorageValidationError("S3_BUCKET_NAME must be configured for s3 backend.")
        client = self._get_s3_client()
        try:
            client.head_bucket(Bucket=self.s3_bucket)
            return True
        except Exception:
            create_kwargs: dict[str, Any] = {"Bucket": self.s3_bucket}
            if self.s3_region and self.s3_region != "us-east-1":
                create_kwargs["CreateBucketConfiguration"] = {
                    "LocationConstraint": self.s3_region
                }
            client.create_bucket(**create_kwargs)
            return True

    def validate_upload(self, *, content: bytes, mime_type: str) -> None:
        if mime_type not in ALLOWED_IMAGE_MIMES:
            raise StorageValidationError(
                f"Unsupported media type '{mime_type}'. Allowed: JPEG, PNG, WebP."
            )
        if not content or len(content) > MAX_UPLOAD_BYTES:
            raise StorageValidationError(
                f"File size must be between 1 byte and {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
            )

    def build_private_key(self, *, customer_id: str, namespace: str, filename: str) -> str:
        safe_name = Path(filename).name.replace("..", "")
        return f"private/customers/{customer_id}/{namespace}/{safe_name}"

    def _assert_customer_ownership(self, *, object_key: str, customer_id: str) -> None:
        expected_prefix = f"private/customers/{customer_id}/"
        if not object_key.startswith(expected_prefix):
            raise StorageValidationError("Access denied: object does not belong to customer.")

    def save_private_object(
        self,
        *,
        customer_id: str,
        namespace: str,
        filename: str,
        content: bytes,
        mime_type: str,
    ) -> StoredObjectRef:
        self.validate_upload(content=content, mime_type=mime_type)
        key = self.build_private_key(
            customer_id=customer_id, namespace=namespace, filename=filename
        )
        if self.backend == "local":
            dest = (self.local_root / key).resolve()
            if not str(dest).startswith(str(self.local_root.resolve())):
                raise StorageValidationError("Invalid storage path.")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        elif self.backend == "s3":
            if not self.s3_bucket:
                raise StorageValidationError("S3_BUCKET_NAME must be configured for s3 backend.")
            client = self._get_s3_client()
            client.put_object(
                Bucket=self.s3_bucket,
                Key=key,
                Body=content,
                ContentType=mime_type,
            )
        else:
            raise StorageValidationError(f"Unsupported storage backend '{self.backend}'.")
        return StoredObjectRef(
            storage_backend=self.backend,
            object_key=key,
            mime_type=mime_type,
            size_bytes=len(content),
            is_private=True,
        )

    def get_private_object(self, *, object_key: str, customer_id: str) -> bytes:
        """Retrieve a private object after enforcing customer ownership."""
        self._assert_customer_ownership(object_key=object_key, customer_id=customer_id)
        if self.backend == "local":
            dest = (self.local_root / object_key).resolve()
            if not str(dest).startswith(str(self.local_root.resolve())) or not dest.is_file():
                raise FileNotFoundError(object_key)
            return dest.read_bytes()
        if self.backend == "s3":
            client = self._get_s3_client()
            resp = client.get_object(Bucket=self.s3_bucket, Key=object_key)
            return resp["Body"].read()
        raise StorageValidationError(f"Unsupported storage backend '{self.backend}'.")

    def delete_private_object(self, *, object_key: str, customer_id: str) -> None:
        """Delete a private object after enforcing customer ownership."""
        self._assert_customer_ownership(object_key=object_key, customer_id=customer_id)
        if self.backend == "local":
            dest = (self.local_root / object_key).resolve()
            if str(dest).startswith(str(self.local_root.resolve())) and dest.is_file():
                dest.unlink()
            return
        if self.backend == "s3":
            client = self._get_s3_client()
            client.delete_object(Bucket=self.s3_bucket, Key=object_key)
            return
        raise StorageValidationError(f"Unsupported storage backend '{self.backend}'.")

    def generate_signed_access_url(
        self, *, object_key: str, customer_id: str, ttl_seconds: int = 300
    ) -> str:
        """Generate an HMAC-signed, expiring access URL scoped to customer ownership."""
        self._assert_customer_ownership(object_key=object_key, customer_id=customer_id)
        exp = int(time.time()) + max(30, ttl_seconds)
        msg = f"{object_key}:{customer_id}:{exp}".encode("utf-8")
        sig = hmac.new(self.signing_secret, msg, hashlib.sha256).hexdigest()
        return f"/api/v1/media/signed?key={object_key}&exp={exp}&sig={sig}"
