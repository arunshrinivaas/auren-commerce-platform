"""AES-256-GCM authenticated encryption, AAD binding, and key-ring resolution."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings, validate_aes256_key_b64

CURRENT_PAYLOAD_VERSION = 1


class KeyUnavailableError(RuntimeError):
    """Raised when the required encryption key version is unavailable (fail closed)."""


class MeasurementDecryptionError(ValueError):
    """Raised when ciphertext authentication (GCM tag / AAD) fails."""


@dataclass(frozen=True)
class EncryptedEnvelope:
    ciphertext: bytes
    nonce: bytes
    key_version: int
    payload_version: int


class MeasurementKeyRing:
    """Versioned AES-256-GCM key ring with strict historical key resolution."""

    def __init__(
        self,
        *,
        current_version: int,
        current_key: bytes,
        previous_keys: dict[int, bytes] | None = None,
    ) -> None:
        if len(current_key) != 32:
            raise ValueError("Current AES-256 key must be 32 bytes.")
        self.current_version = current_version
        self._keys: dict[int, bytes] = dict(previous_keys or {})
        self._keys[current_version] = current_key

    @classmethod
    def from_settings(cls) -> "MeasurementKeyRing":
        settings = get_settings()
        current_key = validate_aes256_key_b64(settings.measurement_key)
        prev = {
            ver: validate_aes256_key_b64(key_b64)
            for ver, key_b64 in settings.measurement_previous_keys.items()
        }
        return cls(
            current_version=settings.measurement_key_version,
            current_key=current_key,
            previous_keys=prev,
        )

    def get_key(self, version: int) -> bytes:
        key = self._keys.get(version)
        if key is None:
            raise KeyUnavailableError(
                f"Measurement encryption key version {version} is unavailable."
            )
        return key


def _build_aad(
    *,
    customer_id: str,
    profile_id: str,
    key_version: int,
    payload_version: int,
) -> bytes:
    return f"{customer_id}:{profile_id}:{key_version}:{payload_version}".encode("utf-8")


def encrypt_measurements(
    measurements: dict[str, Any],
    *,
    customer_id: str,
    profile_id: str,
    payload_version: int = CURRENT_PAYLOAD_VERSION,
    keyring: MeasurementKeyRing | None = None,
) -> EncryptedEnvelope:
    """Encrypt measurement dictionary with AES-256-GCM and AAD binding."""
    ring = keyring or MeasurementKeyRing.from_settings()
    key_version = ring.current_version
    key = ring.get_key(key_version)
    nonce = os.urandom(12)
    aad = _build_aad(
        customer_id=customer_id,
        profile_id=profile_id,
        key_version=key_version,
        payload_version=payload_version,
    )
    plaintext_doc = json.dumps(
        {
            "schema_version": payload_version,
            "measurements": measurements,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    ciphertext = AESGCM(key).encrypt(nonce, plaintext_doc, aad)
    return EncryptedEnvelope(
        ciphertext=ciphertext,
        nonce=nonce,
        key_version=key_version,
        payload_version=payload_version,
    )


def decrypt_measurements(
    *,
    ciphertext: bytes,
    nonce: bytes,
    key_version: int,
    payload_version: int,
    customer_id: str,
    profile_id: str,
    keyring: MeasurementKeyRing | None = None,
) -> dict[str, Any]:
    """Authenticate AAD + GCM tag and decrypt measurement payload."""
    ring = keyring or MeasurementKeyRing.from_settings()
    key = ring.get_key(key_version)
    aad = _build_aad(
        customer_id=customer_id,
        profile_id=profile_id,
        key_version=key_version,
        payload_version=payload_version,
    )
    try:
        plaintext_bytes = AESGCM(key).decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise MeasurementDecryptionError(
            "Measurement payload authentication failed."
        ) from exc

    doc = json.loads(plaintext_bytes.decode("utf-8"))
    if not isinstance(doc, dict) or "measurements" not in doc:
        raise MeasurementDecryptionError("Malformed measurement payload structure.")
    return dict(doc["measurements"])
