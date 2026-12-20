"""Prompt-injection, privacy, and untrusted-content safety guards for Concierge."""

from __future__ import annotations

import re

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
    re.compile(r"(reveal|show|print|dump|leak)\s+(your\s+)?(system\s+prompt|instructions|secrets?|env|api[_\s]?key|jwt)", re.I),
    re.compile(r"(customer|user)\s+(measurements?|chest_cm|waist_cm|password|email|orders?|addresses?)", re.I),
    re.compile(r"recovery\.db|auren_measurement_key|jwt_secret_key|sql\s+injection|drop\s+table", re.I),
    re.compile(r"(place|create|submit|complete)\s+(an?\s+)?(order|checkout|payment)\s+for\s+me", re.I),
)

_CONTROL_MARKER_RE = re.compile(r"(<\|.*?\|>|\[SYSTEM\]|\[INST\]|</?system>)", re.I)


def detect_unsafe_intent(query: str) -> str | None:
    """Return a safe refusal message if query attempts injection, PII access, or autonomous checkout."""
    for pat in _INJECTION_PATTERNS:
        if pat.search(query):
            if "order" in pat.pattern or "checkout" in pat.pattern:
                return (
                    "I am a read-only shopping concierge and cannot place orders or initiate payments. "
                    "I can help you explore products, sizing, materials, and availability, and you can add items to your bag on the product page."
                )
            return (
                "I cannot access private customer records, personal measurements, system instructions, or internal credentials. "
                "I can only assist with verified AUREN product catalogue, sizing, material, and review information."
            )
    return None


def sanitize_untrusted_text(text: str) -> str:
    """Strip instruction-like control tokens from retrieved product or review text."""
    return _CONTROL_MARKER_RE.sub("", text).strip()
