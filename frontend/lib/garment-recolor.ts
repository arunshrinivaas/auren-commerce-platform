"use client";

const previewCache = new Map<string, string>();

function parseHexColor(hex: string): [number, number, number] {
  const cleaned = hex.replace("#", "").trim();
  if (cleaned.length !== 6) {
    throw new Error(`Invalid hex colour: ${hex}`);
  }
  const r = parseInt(cleaned.slice(0, 2), 16);
  const g = parseInt(cleaned.slice(2, 4), 16);
  const b = parseInt(cleaned.slice(4, 6), 16);
  if (Number.isNaN(r) || Number.isNaN(g) || Number.isNaN(b)) {
    throw new Error(`Invalid hex colour: ${hex}`);
  }
  return [r, g, b];
}

function loadImageElement(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`Failed to load image: ${src}`));
    img.src = src;
  });
}

export function getCachedRecoloredUrl(
  sourceSrc: string,
  maskSrc: string,
  targetHex: string
): string | null {
  const key = `${sourceSrc}|${maskSrc}|${targetHex.toUpperCase()}`;
  return previewCache.get(key) ?? null;
}

/**
 * Recolour only the pixels inside `maskSrc` on `sourceSrc` toward `targetHex`
 * using luminance- and texture-preserving Canvas ImageData processing.
 * Pixels outside the mask (alpha === 0) are preserved byte-for-byte.
 */
export async function recolorGarmentImage(
  sourceSrc: string,
  maskSrc: string,
  targetHex: string
): Promise<string> {
  const cacheKey = `${sourceSrc}|${maskSrc}|${targetHex.toUpperCase()}`;
  const cached = previewCache.get(cacheKey);
  if (cached) return cached;

  const [tr, tg, tb] = parseHexColor(targetHex);
  const [srcImg, maskImg] = await Promise.all([
    loadImageElement(sourceSrc),
    loadImageElement(maskSrc),
  ]);

  const w = srcImg.naturalWidth;
  const h = srcImg.naturalHeight;
  if (w === 0 || h === 0) {
    throw new Error("Source image has zero dimensions.");
  }

  const srcCanvas = document.createElement("canvas");
  srcCanvas.width = w;
  srcCanvas.height = h;
  const srcCtx = srcCanvas.getContext("2d");
  if (!srcCtx) throw new Error("2D canvas context unavailable.");
  srcCtx.drawImage(srcImg, 0, 0, w, h);
  const srcData = srcCtx.getImageData(0, 0, w, h).data;

  const maskCanvas = document.createElement("canvas");
  maskCanvas.width = w;
  maskCanvas.height = h;
  const maskCtx = maskCanvas.getContext("2d");
  if (!maskCtx) throw new Error("2D canvas context unavailable.");
  maskCtx.drawImage(maskImg, 0, 0, w, h);
  const maskData = maskCtx.getImageData(0, 0, w, h).data;

  // Compute source garment mean luminance inside mask for relative texture/fold shading
  let maskedPixels = 0;
  let lumSum = 0;
  for (let i = 0; i < w * h; i++) {
    const p = i * 4;
    if (maskData[p] > 128) {
      maskedPixels++;
      lumSum += 0.2126 * srcData[p] + 0.7152 * srcData[p + 1] + 0.0722 * srcData[p + 2];
    }
  }
  const srcMeanLum = maskedPixels > 0 ? Math.max(12, lumSum / maskedPixels) : 64;

  const outCanvas = document.createElement("canvas");
  outCanvas.width = w;
  outCanvas.height = h;
  const outCtx = outCanvas.getContext("2d");
  if (!outCtx) throw new Error("2D canvas context unavailable.");
  const outImg = outCtx.createImageData(w, h);
  const out = outImg.data;

  for (let i = 0; i < w * h; i++) {
    const p = i * 4;
    const alpha = maskData[p] / 255;
    const r = srcData[p];
    const g = srcData[p + 1];
    const b = srcData[p + 2];

    if (alpha === 0) {
      out[p] = r;
      out[p + 1] = g;
      out[p + 2] = b;
      out[p + 3] = srcData[p + 3];
    } else {
      const lum = 0.2126 * r + 0.7152 * g + 0.0722 * b;
      const shade = Math.min(1.45, Math.max(0.35, lum / srcMeanLum));
      const tone = 0.55 + 0.38 * shade;
      const nr = Math.min(255, Math.round(tr * tone));
      const ng = Math.min(255, Math.round(tg * tone));
      const nb = Math.min(255, Math.round(tb * tone));

      out[p] = Math.round(r * (1 - alpha) + nr * alpha);
      out[p + 1] = Math.round(g * (1 - alpha) + ng * alpha);
      out[p + 2] = Math.round(b * (1 - alpha) + nb * alpha);
      out[p + 3] = srcData[p + 3];
    }
  }

  outCtx.putImageData(outImg, 0, 0);
  const dataUrl = outCanvas.toDataURL("image/jpeg", 0.92);
  previewCache.set(cacheKey, dataUrl);
  return dataUrl;
}
