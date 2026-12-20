"""Application configuration for the AUREN commerce module."""

import base64
import json
import os
import secrets
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")

_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(32)
_EPHEMERAL_DEV_MEASUREMENT_KEY = base64.urlsafe_b64encode(os.urandom(32)).decode("ascii")


def _parse_previous_keys(raw: str) -> dict[int, str]:
    """Parse AUREN_MEASUREMENT_PREVIOUS_KEYS from JSON object or 'ver:key,...' format."""
    cleaned = raw.strip()
    if not cleaned:
        return {}
    result: dict[int, str] = {}
    if cleaned.startswith("{"):
        parsed = json.loads(cleaned)
        for k, v in parsed.items():
            result[int(k)] = str(v).strip()
        return result
    for entry in cleaned.split(","):
        entry = entry.strip()
        if not entry:
            continue
        ver_str, key_str = entry.split(":", 1)
        result[int(ver_str.strip())] = key_str.strip()
    return result


def validate_aes256_key_b64(key_b64: str) -> bytes:
    """Decode and validate a base64-encoded 32-byte AES-256 key."""
    try:
        raw = base64.urlsafe_b64decode(key_b64.encode("ascii"))
    except Exception as exc:
        raise ValueError("Measurement encryption key is not valid base64.") from exc
    if len(raw) != 32:
        raise ValueError("Measurement encryption key must decode to exactly 32 bytes.")
    return raw


@dataclass(frozen=True)
class Settings:
    """Environment-backed settings for AUREN commerce."""

    environment: str
    commerce_database_url: str
    currency: str
    image_base_path: str
    sql_echo: bool
    cors_origins: tuple[str, ...]
    jwt_secret_key: str
    jwt_algorithm: str
    jwt_expire_minutes: int
    measurement_key: str
    measurement_key_version: int
    measurement_previous_keys: dict[int, str]
    curation_similarity_threshold: float
    consultation_fee_policy: str
    measurement_order_retention_days: int
    rag_backend: str
    embedding_provider: str
    embedding_model: str
    concierge_provider: str
    concierge_model: str
    gemini_api_key: str
    enable_demo_reviews: bool = False
    recon_kafka_enabled: bool = False
    recon_kafka_bootstrap_servers: str = "127.0.0.1:9092"
    recon_kafka_client_id: str = "auren-commerce-outbox"
    recon_kafka_publish_timeout: float = 5.0
    recon_kafka_retry_limit: int = 5
    demo_fault_injection_enabled: bool = False
    recon_service_token: str = ""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached AUREN commerce settings without exposing secrets."""
    environment = os.getenv("ENVIRONMENT", "development")
    raw_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    cors_origins = tuple(
        origin.strip() for origin in raw_origins.split(",") if origin.strip()
    )

    jwt_secret = os.getenv("JWT_SECRET_KEY", "").strip()
    if not jwt_secret:
        if environment.lower() == "production":
            raise RuntimeError("JWT_SECRET_KEY must be set in production.")
        jwt_secret = _EPHEMERAL_DEV_SECRET

    measurement_key = os.getenv("AUREN_MEASUREMENT_KEY", "").strip()
    if not measurement_key:
        if environment.lower() == "production":
            raise RuntimeError("AUREN_MEASUREMENT_KEY must be set in production.")
        measurement_key = _EPHEMERAL_DEV_MEASUREMENT_KEY
    else:
        validate_aes256_key_b64(measurement_key)

    measurement_key_version = int(os.getenv("AUREN_MEASUREMENT_KEY_VERSION", "1"))
    if measurement_key_version < 1:
        raise RuntimeError("AUREN_MEASUREMENT_KEY_VERSION must be >= 1.")

    previous_keys = _parse_previous_keys(os.getenv("AUREN_MEASUREMENT_PREVIOUS_KEYS", ""))
    for prev_key in previous_keys.values():
        validate_aes256_key_b64(prev_key)

    similarity_threshold = float(os.getenv("CURATION_SIMILARITY_THRESHOLD", "0.75"))
    consultation_policy = os.getenv("CONSULTATION_FEE_POLICY", "FREE").strip().upper()
    if consultation_policy not in ("FREE", "PAID"):
        raise RuntimeError("CONSULTATION_FEE_POLICY must be 'FREE' or 'PAID'.")
    retention_days = int(os.getenv("MEASUREMENT_ORDER_RETENTION_DAYS", "30"))
    expire_minutes = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))

    return Settings(
        environment=environment,
        commerce_database_url=os.getenv(
            "COMMERCE_DATABASE_URL",
            "sqlite+aiosqlite:///./auren_commerce.db",
        ),
        currency=os.getenv("COMMERCE_CURRENCY", "INR"),
        image_base_path=os.getenv("AUREN_IMAGE_BASE_PATH", "/images/products"),
        sql_echo=os.getenv("COMMERCE_SQL_ECHO", "false").lower() == "true",
        cors_origins=cors_origins,
        jwt_secret_key=jwt_secret,
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        jwt_expire_minutes=expire_minutes,
        measurement_key=measurement_key,
        measurement_key_version=measurement_key_version,
        measurement_previous_keys=previous_keys,
        curation_similarity_threshold=similarity_threshold,
        consultation_fee_policy=consultation_policy,
        measurement_order_retention_days=retention_days,
        rag_backend=os.getenv("AUREN_RAG_BACKEND", "sqlite_hybrid").strip(),
        embedding_provider=os.getenv("AUREN_EMBEDDING_PROVIDER", "local_hash").strip(),
        embedding_model=os.getenv("AUREN_EMBEDDING_MODEL", "auren-local-v1").strip(),
        concierge_provider=os.getenv("AUREN_CONCIERGE_PROVIDER", "deterministic_grounded").strip(),
        concierge_model=os.getenv("AUREN_CONCIERGE_MODEL", "gemini-2.5-flash").strip(),
        gemini_api_key=(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip(),
        enable_demo_reviews=(
            False
            if environment.lower() == "production"
            else os.getenv("AUREN_ENABLE_DEMO_REVIEWS", "false").strip().lower() == "true"
        ),
        recon_kafka_enabled=os.getenv("RECON_KAFKA_ENABLED", "false").strip().lower() == "true",
        recon_kafka_bootstrap_servers=os.getenv("RECON_KAFKA_BOOTSTRAP_SERVERS", "127.0.0.1:9092").strip(),
        recon_kafka_client_id=os.getenv("RECON_KAFKA_CLIENT_ID", "auren-commerce-outbox").strip(),
        recon_kafka_publish_timeout=float(os.getenv("RECON_KAFKA_PUBLISH_TIMEOUT", "5.0")),
        recon_kafka_retry_limit=int(os.getenv("RECON_KAFKA_RETRY_LIMIT", "5")),
        demo_fault_injection_enabled=(
            False
            if environment.lower() == "production"
            else os.getenv("AUREN_DEMO_FAULT_INJECTION_ENABLED", "false").strip().lower() == "true"
        ),
        recon_service_token=os.getenv("RECON_SERVICE_TOKEN", "").strip(),
    )
