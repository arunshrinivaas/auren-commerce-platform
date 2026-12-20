"""Environment-driven embedding and LLM provider abstractions for AUREN RAG."""

from __future__ import annotations

import hashlib
import math
import re
from functools import lru_cache

from app.core.config import get_settings

LOCAL_EMBEDDING_DIM = 256
_WORD_RE = re.compile(r"[a-z0-9]{2,}")

# Domain-aligned synonym expansion for local semantic matching (no fabricated specs)
_SYNONYMS: dict[str, tuple[str, ...]] = {
    "shirt": ("overshirt", "poplin", "oxford", "camp", "broadcloth", "flannel"),
    "trouser": ("trousers", "chino", "pleated", "drawstring", "pants"),
    "denim": ("jeans", "selvedge", "indigo"),
    "jacket": ("blouson", "mac", "coat", "outerwear", "blazer"),
    "sweater": ("knitwear", "merino", "crewneck", "cardigan", "polo"),
    "shoe": ("shoes", "loafer", "sneaker", "boot", "derby", "sandal", "footwear"),
    "skincare": ("cleanser", "moisturiser", "serum", "sunscreen", "spf", "exfoliating"),
    "fragrance": ("perfume", "edp", "parfum", "scent", "woody", "fresh"),
    "underwear": ("boxer", "brief", "trunk", "undershirt", "form"),
    "summer": ("linen", "lightweight", "breathable", "cotton", "camp"),
    "winter": ("wool", "merino", "flannel", "heavyweight", "cashmere"),
    "work": ("office", "tailored", "oxford", "derby", "loafer", "blazer"),
}


def _tokenize_with_trigrams(text: str) -> list[str]:
    lowered = text.lower()
    words = _WORD_RE.findall(lowered)
    tokens: list[str] = []
    for w in words:
        tokens.append(f"w:{w}")
        for syn in _SYNONYMS.get(w, ()):
            tokens.append(f"s:{syn}")
        if len(w) >= 4:
            for i in range(len(w) - 2):
                tokens.append(f"g:{w[i:i+3]}")
    return tokens


def compute_local_embedding(text: str, dim: int = LOCAL_EMBEDDING_DIM) -> list[float]:
    """Compute an L2-normalized deterministic feature-hashed semantic vector."""
    vec = [0.0] * dim
    for tok in _tokenize_with_trigrams(text):
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        weight = 1.5 if tok.startswith("w:") else (0.7 if tok.startswith("s:") else 0.45)
        vec[idx] += sign * weight
    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0.0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


@lru_cache(maxsize=512)
def embed_query_text(text: str) -> tuple[list[float], str, str]:
    """Embed a query string using the configured provider, falling back to local_hash."""
    settings = get_settings()
    if settings.embedding_provider == "gemini" and settings.gemini_api_key:
        try:
            from google import genai  # type: ignore

            client = genai.Client(api_key=settings.gemini_api_key)
            res = client.models.embed_content(
                model=settings.embedding_model,
                contents=text,
            )
            vals = list(res.embeddings[0].values)
            return (vals, "gemini", settings.embedding_model)
        except Exception:
            pass
    return (
        compute_local_embedding(text),
        "local_hash",
        "auren-local-v1",
    )


def embed_document_text(text: str) -> tuple[list[float], str, str]:
    """Embed a document chunk using configured provider with deterministic fallback."""
    return embed_query_text(text)
