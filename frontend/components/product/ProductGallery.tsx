"use client";

import { ChevronLeft, ChevronRight, Expand, X } from "lucide-react";
import React, { useCallback, useEffect, useState } from "react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import type { MappedGalleryImage } from "@/lib/media-assets";

interface ProductGalleryProps {
  images: MappedGalleryImage[];
  referenceImages?: MappedGalleryImage[];
  isColorMatched?: boolean;
  isComingSoon?: boolean;
  categoryName?: string;
  selectedColor?: string;
  selectedColorHex?: string;
  photographedColor?: string | null;
  productName: string;
}

export function ProductGallery({
  images,
  referenceImages = [],
  isColorMatched = true,
  isComingSoon = false,
  categoryName = "",
  selectedColor = "",
  selectedColorHex = "#252522",
  photographedColor = null,
  productName,
}: ProductGalleryProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const [lightboxOpen, setLightboxOpen] = useState(false);

  const displayedImages = images.length > 0 ? images : referenceImages;
  const isShowingReference = !isColorMatched && images.length === 0 && referenceImages.length > 0;

  const activeImage = displayedImages[activeIndex] ?? displayedImages[0] ?? null;
  const hasMultiple = displayedImages.length > 1;

  const goToPrev = useCallback(() => {
    setActiveIndex((prev) =>
      prev === 0 ? displayedImages.length - 1 : prev - 1
    );
  }, [displayedImages.length]);

  const goToNext = useCallback(() => {
    setActiveIndex((prev) =>
      prev === displayedImages.length - 1 ? 0 : prev + 1
    );
  }, [displayedImages.length]);

  useEffect(() => {
    if (!lightboxOpen) return;

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setLightboxOpen(false);
      } else if (e.key === "ArrowLeft" && hasMultiple) {
        goToPrev();
      } else if (e.key === "ArrowRight" && hasMultiple) {
        goToNext();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [lightboxOpen, hasMultiple, goToPrev, goToNext]);

  if (!activeImage) {
    if (isComingSoon) {
      return (
        <div
          data-testid="concept-plate-fallback"
          data-selected-color={selectedColor}
          className="flex aspect-[3/4] flex-col justify-between border border-[#252522]/15 bg-[#EAE8E2] p-6 sm:p-8"
        >
          <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.2em] text-[#888780]">
            <span>AUREN · Archival Specification</span>
            <span>By Enquiry</span>
          </div>
          <div className="my-auto flex flex-col items-center justify-center text-center">
            <span
              aria-hidden="true"
              className="h-10 w-10 rounded-full border border-[#252522]/30 ring-2 ring-[#F7F6F3]"
              style={{ backgroundColor: selectedColorHex }}
            />
            <p className="mt-5 text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              {categoryName || "AUREN Catalogue"}
            </p>
            <p className="mt-2 text-sm font-medium uppercase tracking-[0.16em] text-[#111111] max-w-[28ch]">
              {productName}
              {selectedColor ? ` — ${selectedColor}` : ""}
            </p>
            <p className="mt-2 max-w-[34ch] text-xs leading-relaxed text-[#888780]">
              Studio photography is being prepared for this piece. Contact our client advisors for fabric and sizing details.
            </p>
          </div>
          <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.16em] text-[#888780]">
            <span>Archival Reference</span>
            <span>3:4</span>
          </div>
        </div>
      );
    }

    return (
      <div
        data-testid="variant-image-fallback"
        data-selected-color={selectedColor}
        className="flex aspect-[3/4] flex-col items-center justify-center border border-[#252522]/15 bg-[#EAE8E2] p-6 text-center"
      >
        <span
          aria-hidden="true"
          className="h-10 w-10 rounded-full border border-[#252522]/30 ring-2 ring-[#F7F6F3]"
          style={{ backgroundColor: selectedColorHex }}
        />
        <p className="mt-4 text-xs font-medium uppercase tracking-[0.16em] text-[#111111]">
          {productName} — {selectedColor}
        </p>
        <p className="mt-1.5 text-xs text-[#888780]">
          Product photography unavailable.
        </p>
      </div>
    );
  }

  return (
    <div
      className="space-y-3"
      data-testid="product-gallery"
      data-selected-color={selectedColor}
      data-is-studio-reference={isShowingReference ? "true" : "false"}
    >
      {/* Honest Colourway Notice when displaying Studio Reference */}
      {isComingSoon ? (
        <div
          data-testid="concept-image-notice"
          className="flex items-center justify-between gap-3 border border-[#252522]/15 bg-[#EAE8E2]/65 px-3.5 py-2 text-xs text-[#252522]"
        >
          <span>Studio Reference</span>
          <span className="shrink-0 text-[10px] uppercase tracking-[0.14em] text-[#888780]">
            By Enquiry
          </span>
        </div>
      ) : null}

      {isShowingReference && photographedColor ? (
        <div
          data-testid="variant-reference-notice"
          data-selected-color={selectedColor}
          className="flex items-center justify-between gap-3 border border-[#252522]/15 bg-[#EAE8E2]/65 px-3.5 py-2.5 text-xs text-[#252522]"
        >
          <div className="flex items-center gap-2.5 min-w-0">
            <span
              aria-hidden="true"
              className="h-3.5 w-3.5 shrink-0 rounded-full border border-[#252522]/35 ring-1 ring-[#F7F6F3]"
              style={{ backgroundColor: selectedColorHex }}
            />
            <span className="truncate">
              Selected: <strong className="font-medium text-[#111111]">{selectedColor}</strong>
              {" · "}Studio reference shown in {photographedColor}
            </span>
          </div>
          <span className="shrink-0 text-[10px] uppercase tracking-[0.14em] text-[#888780]">
            Cut &amp; Detail
          </span>
        </div>
      ) : null}

      <div className="mx-auto flex w-full max-w-[600px] flex-col-reverse gap-3 sm:gap-4 lg:max-w-none lg:flex-row">
        {/* Thumbnail Navigation Strip */}
        {hasMultiple ? (
          <div
            role="tablist"
            aria-label={`${productName} gallery thumbnails`}
            className="flex touch-pan-x gap-2.5 overflow-x-auto pb-1 lg:w-16 lg:shrink-0 lg:flex-col lg:overflow-visible lg:pb-0 xl:w-20"
          >
            {displayedImages.map((img, idx) => {
              const isSelected = idx === activeIndex;
              return (
                <button
                  key={img.id}
                  type="button"
                  role="tab"
                  aria-selected={isSelected}
                  aria-label={`View ${img.view_label} of ${productName}`}
                  onClick={() => setActiveIndex(idx)}
                  className={`relative aspect-[3/4] w-16 shrink-0 overflow-hidden border transition-all sm:w-20 lg:w-full ${
                    isSelected
                      ? "border-[#111111] ring-1 ring-[#111111]"
                      : "border-[#252522]/15 opacity-70 hover:opacity-100 hover:border-[#252522]/40"
                  }`}
                >
                  <MediaFrame
                    imagePath={img.image_path}
                    alt={img.alt_text}
                    label={img.view_label}
                    aspectClass="aspect-[3/4]"
                    className="border-0"
                  />
                </button>
              );
            })}
          </div>
        ) : null}

        {/* Main Image Stage */}
        <div className="relative min-w-0 flex-1 group" data-testid="gallery-main-image">
          <button
            type="button"
            onClick={() => activeImage.image_path && setLightboxOpen(true)}
            aria-label={
              activeImage.image_path
                ? `Enlarge ${activeImage.alt_text}`
                : activeImage.alt_text
            }
            className={`block w-full text-left ${
              activeImage.image_path ? "cursor-zoom-in" : "cursor-default"
            }`}
          >
            <MediaFrame
              imagePath={activeImage.image_path}
              alt={activeImage.alt_text}
              label={productName}
              sublabel={activeImage.view_label}
              aspectClass="aspect-[3/4]"
              priority
            />
          </button>

          {/* View Label Pill */}
          <div className="pointer-events-none absolute bottom-3 left-3 bg-[#F7F6F3]/90 px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.16em] text-[#252522] border border-[#252522]/10 backdrop-blur-xs">
            {isShowingReference && photographedColor
              ? `${photographedColor} Ref · ${activeImage.view_label}`
              : activeImage.view_label}
            {hasMultiple ? ` · ${activeIndex + 1}/${displayedImages.length}` : ""}
          </div>

          {/* Zoom Trigger */}
          {activeImage.image_path ? (
            <button
              type="button"
              onClick={() => setLightboxOpen(true)}
              aria-label="Open full-screen image zoom"
              className="absolute top-3 right-3 flex h-9 w-9 items-center justify-center border border-[#252522]/15 bg-[#F7F6F3]/90 text-[#111111] backdrop-blur-xs transition-colors hover:bg-[#111111] hover:text-[#F7F6F3]"
            >
              <Expand className="h-3.5 w-3.5 stroke-[1.5]" />
            </button>
          ) : null}

          {/* Prev/Next Controls */}
          {hasMultiple ? (
            <>
              <button
                type="button"
                onClick={goToPrev}
                aria-label="Previous product image"
                className="absolute left-3 top-1/2 -translate-y-1/2 flex h-9 w-9 items-center justify-center border border-[#252522]/15 bg-[#F7F6F3]/90 text-[#111111] backdrop-blur-xs transition-opacity lg:opacity-0 lg:group-hover:opacity-100 hover:bg-[#111111] hover:text-[#F7F6F3]"
              >
                <ChevronLeft className="h-4 w-4 stroke-[1.5]" />
              </button>
              <button
                type="button"
                onClick={goToNext}
                aria-label="Next product image"
                className="absolute right-3 top-1/2 -translate-y-1/2 flex h-9 w-9 items-center justify-center border border-[#252522]/15 bg-[#F7F6F3]/90 text-[#111111] backdrop-blur-xs transition-opacity lg:opacity-0 lg:group-hover:opacity-100 hover:bg-[#111111] hover:text-[#F7F6F3]"
              >
                <ChevronRight className="h-4 w-4 stroke-[1.5]" />
              </button>
            </>
          ) : null}
        </div>
      </div>

      {/* Lightbox Modal */}
      {lightboxOpen && activeImage.image_path ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`${productName} — ${activeImage.view_label}`}
          className="fixed inset-0 z-50 flex flex-col bg-[#111111]/95 text-[#F7F6F3]"
        >
          <div className="flex items-center justify-between border-b border-[#F7F6F3]/10 px-4 py-3.5 sm:px-8">
            <div className="flex items-center gap-3">
              <span className="text-xs font-medium uppercase tracking-[0.18em]">
                {productName}
              </span>
              <span className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
                {activeImage.view_label}
                {hasMultiple ? ` (${activeIndex + 1}/${displayedImages.length})` : ""}
              </span>
            </div>
            <button
              type="button"
              onClick={() => setLightboxOpen(false)}
              aria-label="Close lightbox"
              className="flex h-9 w-9 items-center justify-center border border-[#F7F6F3]/20 text-[#F7F6F3] transition-colors hover:bg-[#F7F6F3] hover:text-[#111111]"
            >
              <X className="h-4 w-4 stroke-[1.5]" />
            </button>
          </div>

          <div className="relative flex flex-1 items-center justify-center p-4 sm:p-8 overflow-hidden">
            <img
              src={activeImage.image_path}
              alt={activeImage.alt_text}
              className="max-h-full max-w-full object-contain"
            />

            {hasMultiple ? (
              <>
                <button
                  type="button"
                  onClick={goToPrev}
                  aria-label="Previous image"
                  className="absolute left-4 top-1/2 -translate-y-1/2 flex h-10 w-10 items-center justify-center border border-[#F7F6F3]/20 bg-[#111111]/80 text-[#F7F6F3] transition-colors hover:bg-[#F7F6F3] hover:text-[#111111]"
                >
                  <ChevronLeft className="h-5 w-5 stroke-[1.5]" />
                </button>
                <button
                  type="button"
                  onClick={goToNext}
                  aria-label="Next image"
                  className="absolute right-4 top-1/2 -translate-y-1/2 flex h-10 w-10 items-center justify-center border border-[#F7F6F3]/20 bg-[#111111]/80 text-[#F7F6F3] transition-colors hover:bg-[#F7F6F3] hover:text-[#111111]"
                >
                  <ChevronRight className="h-5 w-5 stroke-[1.5]" />
                </button>
              </>
            ) : null}
          </div>

          {hasMultiple ? (
            <div className="flex justify-center gap-2 border-t border-[#F7F6F3]/10 px-4 py-3 overflow-x-auto">
              {displayedImages.map((img, idx) => (
                <button
                  key={img.id}
                  type="button"
                  onClick={() => setActiveIndex(idx)}
                  className={`px-3 py-1.5 text-[10px] uppercase tracking-[0.16em] border transition-colors ${
                    idx === activeIndex
                      ? "border-[#F7F6F3] bg-[#F7F6F3] text-[#111111]"
                      : "border-[#F7F6F3]/20 text-[#F7F6F3]/70 hover:text-[#F7F6F3]"
                  }`}
                >
                  {img.view_label}
                </button>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
