"""Provider-independent ImageGenerationProvider for AUREN AI Outfit Visualizer."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Protocol

from app.core.config import get_settings


class ImageProviderError(Exception):
    """Base image generation provider error."""


class ImageProviderQuotaError(ImageProviderError):
    """Raised on HTTP 429 / RESOURCE_EXHAUSTED — never retried repeatedly."""


class ImageProviderTimeoutError(ImageProviderError):
    """Raised when image generation exceeds its bounded timeout."""


@dataclass(frozen=True)
class ImageGenerationResult:
    image_bytes: bytes
    mime_type: str
    provider_name: str
    model_name: str


class ImageGenerationProvider(Protocol):
    async def generate_image(
        self, *, prompt: str, timeout_seconds: float = 12.0
    ) -> ImageGenerationResult: ...


class UnconfiguredImageProvider:
    """Used when no live image generation API key is configured."""

    async def generate_image(
        self, *, prompt: str, timeout_seconds: float = 12.0
    ) -> ImageGenerationResult:
        _ = (prompt, timeout_seconds)
        raise ImageProviderError("External image generation provider is not configured.")


class GeminiImageGenerationProvider:
    """Gemini / Imagen adapter with bounded timeout and strict no-retry on 429 quota errors."""

    def __init__(self, api_key: str, model: str = "imagen-3.0-generate-002") -> None:
        self.api_key = api_key
        self.model = model

    async def generate_image(
        self, *, prompt: str, timeout_seconds: float = 12.0
    ) -> ImageGenerationResult:
        from google import genai  # type: ignore

        def _call() -> bytes:
            client = genai.Client(api_key=self.api_key)
            res = client.models.generate_images(
                model=self.model,
                prompt=prompt,
                config={"number_of_images": 1},
            )
            generated = getattr(res, "generated_images", None) or []
            if not generated:
                raise ImageProviderError("Provider returned no generated images.")
            img_obj = generated[0].image
            raw = getattr(img_obj, "image_bytes", None)
            if not raw:
                raise ImageProviderError("Provider returned empty image bytes.")
            return bytes(raw)

        try:
            raw_bytes = await asyncio.wait_for(
                asyncio.to_thread(_call), timeout=timeout_seconds
            )
            return ImageGenerationResult(
                image_bytes=raw_bytes,
                mime_type="image/png",
                provider_name="gemini_imagen",
                model_name=self.model,
            )
        except asyncio.TimeoutError as exc:
            raise ImageProviderTimeoutError(
                f"Image generation timed out after {timeout_seconds:.1f}s."
            ) from exc
        except ImageProviderError:
            raise
        except Exception as exc:
            msg = str(exc)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                raise ImageProviderQuotaError(
                    "Image generation quota exhausted; using editorial outfit composition fallback."
                ) from exc
            raise ImageProviderError(f"Image generation failed: {msg}") from exc


def get_image_generation_provider() -> ImageGenerationProvider:
    settings = get_settings()
    if settings.concierge_provider == "gemini" and settings.gemini_api_key:
        return GeminiImageGenerationProvider(settings.gemini_api_key)
    return UnconfiguredImageProvider()
