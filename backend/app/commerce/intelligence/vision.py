"""Provider-independent VisionAnalysisProvider for Digital Wardrobe garment classification."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Protocol

from app.core.config import get_settings


@dataclass(frozen=True)
class VisionProposal:
    category: str
    garment_type: str
    dominant_colors: list[str]
    pattern: str
    silhouette: str
    style: str
    visible_features: list[str]
    material: str | None
    material_confirmed: bool
    confidence: float
    provider_name: str


class VisionAnalysisProvider(Protocol):
    async def analyse_garment(
        self, *, image_bytes: bytes, mime_type: str, hint_name: str = ""
    ) -> VisionProposal: ...


def _infer_from_hint(hint_name: str) -> tuple[str, str, list[str]]:
    lower = hint_name.lower()
    if any(k in lower for k in ("trouser", "chino", "pant")):
        return ("Trousers", "Tailored Trouser", ["Charcoal"])
    if any(k in lower for k in ("denim", "jean")):
        return ("Denim", "Straight Denim", ["Indigo"])
    if any(k in lower for k in ("jacket", "coat", "blazer", "blouson", "mac")):
        return ("Outerwear", "Structured Jacket", ["Charcoal"])
    if any(k in lower for k in ("knit", "merino", "cardigan", "sweater", "rollneck")):
        return ("Knitwear", "Fine Knit", ["Charcoal"])
    if any(k in lower for k in ("sneaker", "loafer", "boot", "derby", "sandal", "shoe")):
        return ("Footwear", "Leather Footwear", ["Black"])
    if any(k in lower for k in ("tee", "t-shirt", "polo")):
        return ("T-shirts", "Heavy Jersey Tee", ["Warm White"])
    if any(k in lower for k in ("bag", "tote", "duffel", "backpack")):
        return ("Bags", "Leather Carry", ["Black"])
    if any(k in lower for k in ("ring", "chain", "bracelet", "cufflink")):
        return ("Jewellery", "Silver Jewellery", ["Silver"])
    if any(k in lower for k in ("cleanser", "serum", "perfume", "parfum", "trimmer", "moisturiser")):
        return ("Grooming", "Daily Grooming", ["Neutral"])
    if any(k in lower for k in ("belt", "sunglasses", "wallet", "scarf", "cap")):
        return ("Accessories", "Everyday Accessory", ["Black"])
    return ("Shirts", "Overshirt", ["Warm White"])


class DeterministicFallbackVisionProvider:
    """Safe offline/fallback vision proposal when external multimodal quota/key is unavailable."""

    async def analyse_garment(
        self, *, image_bytes: bytes, mime_type: str, hint_name: str = ""
    ) -> VisionProposal:
        _ = (image_bytes, mime_type)
        category, garment_type, colors = _infer_from_hint(hint_name)
        return VisionProposal(
            category=category,
            garment_type=garment_type,
            dominant_colors=colors,
            pattern="Solid",
            silhouette="Regular",
            style="Minimal",
            visible_features=["Needs customer confirmation"],
            material=None,
            material_confirmed=False,
            confidence=0.45,
            provider_name="deterministic_fallback",
        )


class GeminiVisionProvider:
    """Gemini multimodal garment classifier (material stays uncertain unless high confidence)."""

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self.api_key = api_key
        self.model = model

    async def analyse_garment(
        self, *, image_bytes: bytes, mime_type: str, hint_name: str = ""
    ) -> VisionProposal:
        from google import genai  # type: ignore
        from google.genai import types  # type: ignore

        client = genai.Client(api_key=self.api_key)
        prompt = (
            "Classify this menswear/lifestyle item into JSON with keys: "
            "category (one of Shirts, T-shirts, Trousers, Denim, Outerwear, Knitwear, Footwear, Accessories, Jewellery, Bags, Grooming), "
            "garment_type, dominant_colors (list of strings), pattern, silhouette, style, "
            "visible_features (list of strings), material (null if uncertain), confidence (0.0-1.0). "
            "Return ONLY valid JSON."
        )
        res = client.models.generate_content(
            model=self.model,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt,
            ],
        )
        raw = (res.text or "").strip()
        match = re.search(r"\{.*\}", raw, re.S)
        data = json.loads(match.group(0) if match else raw)
        conf = float(data.get("confidence") or 0.75)
        return VisionProposal(
            category=str(data.get("category") or "Shirts"),
            garment_type=str(data.get("garment_type") or "Garment"),
            dominant_colors=[str(c) for c in (data.get("dominant_colors") or [])][:4],
            pattern=str(data.get("pattern") or "Solid"),
            silhouette=str(data.get("silhouette") or "Regular"),
            style=str(data.get("style") or "Minimal"),
            visible_features=[str(f) for f in (data.get("visible_features") or [])][:6],
            material=str(data["material"]) if (data.get("material") and conf >= 0.85) else None,
            material_confirmed=False,
            confidence=conf,
            provider_name="gemini_vision",
        )


def get_vision_provider() -> VisionAnalysisProvider:
    settings = get_settings()
    if settings.concierge_provider == "gemini" and settings.gemini_api_key:
        return GeminiVisionProvider(settings.gemini_api_key, settings.concierge_model)
    return DeterministicFallbackVisionProvider()
