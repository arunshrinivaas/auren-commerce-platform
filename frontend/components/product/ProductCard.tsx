import Link from "next/link";
import React from "react";

import { CompareButton } from "@/components/product/CompareButton";
import { WishlistButton } from "@/components/product/WishlistButton";
import { MediaFrame } from "@/components/shared/MediaFrame";
import { formatINR } from "@/lib/format";
import {
  getProductHoverImage,
  getProductPrimaryImage,
} from "@/lib/media-assets";
import type { ProductListItem } from "@/types/commerce";

interface ProductCardProps {
  product: ProductListItem;
}

export function ProductCard({ product }: ProductCardProps) {
  const isComingSoon = Boolean(product.is_coming_soon);
  const isImageReady = product.image_readiness
    ? product.image_readiness === "READY"
    : Boolean(product.primary_image?.image_path);
  const primaryImage = !isImageReady
    ? null
    : isComingSoon
      ? (product.primary_image?.image_path ?? null)
      : getProductPrimaryImage(product.slug, product.primary_image?.image_path);
  const hoverImage =
    !isImageReady || isComingSoon ? null : getProductHoverImage(product.slug);

  return (
    <div
      data-testid="product-card"
      data-image-readiness={isImageReady ? "READY" : "COMING_SOON"}
      className="group relative @container"
    >
      <div className="relative overflow-hidden">
        <Link href={`/products/${product.slug}`} className="block">
          <MediaFrame
            imagePath={primaryImage}
            hoverImagePath={hoverImage}
            alt={
              isImageReady
                ? product.primary_image?.alt_text || product.name
                : `${product.name} — Coming Soon`
            }
            label={product.category_name}
            sublabel={isImageReady ? product.name : "Coming Soon"}
            aspectClass="aspect-[3/4] max-h-[520px] w-full"
          />
        </Link>
        {product.is_new_arrival && isImageReady && !isComingSoon ? (
          <span className="pointer-events-none absolute top-2.5 left-2.5 @min-[240px]:top-3 @min-[240px]:left-3 bg-[#F7F6F3]/95 px-2 py-0.5 @min-[240px]:px-2.5 @min-[240px]:py-1 text-[9px] @min-[240px]:text-[10px] font-medium uppercase tracking-[0.16em] text-[#252522] border border-[#252522]/15">
            New
          </span>
        ) : null}
        {!isImageReady ? (
          <span
            data-testid="coming-soon-badge"
            className="pointer-events-none absolute top-2.5 right-2.5 @min-[240px]:top-3 @min-[240px]:right-3 bg-[#F7F6F3]/95 px-2 py-0.5 @min-[240px]:px-2.5 @min-[240px]:py-1 text-[9px] @min-[240px]:text-[10px] font-medium uppercase tracking-[0.14em] text-[#252522] border border-[#252522]/20"
          >
            Coming Soon
          </span>
        ) : isComingSoon || !product.in_stock ? (
          <span
            data-testid="unavailable-badge"
            className="pointer-events-none absolute top-2.5 right-2.5 @min-[240px]:top-3 @min-[240px]:right-3 bg-[#F7F6F3]/95 px-2 py-0.5 @min-[240px]:px-2.5 @min-[240px]:py-1 text-[9px] @min-[240px]:text-[10px] font-medium uppercase tracking-[0.14em] text-[#252522] border border-[#252522]/20"
          >
            By Enquiry
          </span>
        ) : product.is_purchasable ? (
          <span
            data-testid="ready-to-ship-badge"
            className="pointer-events-none absolute top-2.5 right-2.5 @min-[240px]:top-3 @min-[240px]:right-3 bg-[#F7F6F3]/95 px-2 py-0.5 @min-[240px]:px-2.5 @min-[240px]:py-1 text-[9px] @min-[240px]:text-[10px] font-medium uppercase tracking-[0.14em] text-[#111111] border border-[#252522]/20"
          >
            Ready to Ship
          </span>
        ) : null}
        <CompareButton
          productId={product.id}
          productSlug={product.slug}
          productName={product.name}
          className="absolute bottom-2.5 left-2.5 @min-[240px]:bottom-3 @min-[240px]:left-3 z-10"
        />
        <WishlistButton
          productId={product.id}
          productSlug={product.slug}
          productName={product.name}
          className="absolute bottom-2.5 right-2.5 @min-[240px]:bottom-3 @min-[240px]:right-3 z-10"
        />
      </div>

      <Link href={`/products/${product.slug}`} className="block">
        <div className="mt-3 @min-[240px]:mt-4 flex flex-col gap-1 @min-[220px]:flex-row @min-[220px]:items-start @min-[220px]:justify-between @min-[220px]:gap-3">
          <div className="min-w-0">
            <h3 className="text-[13px] @min-[240px]:text-sm font-medium text-[#111111] transition-colors group-hover:text-[#792F36] line-clamp-1">
              {product.name}
            </h3>
            <p className="mt-0.5 text-[11px] @min-[240px]:text-xs text-[#888780] line-clamp-1">
              {product.subtitle}
            </p>
          </div>
          <p className="shrink-0 text-[13px] @min-[240px]:text-sm font-medium text-[#252522]">
            {formatINR(product.price_paise)}
          </p>
        </div>

        {product.available_colors.length > 0 ? (
          <div className="mt-2.5 @min-[240px]:mt-3 flex items-center gap-2">
            <div className="flex items-center gap-1.5">
              {product.available_colors.map((color) => (
                <span
                  key={color.name}
                  title={color.name}
                  aria-label={color.name}
                  className="h-2.5 w-2.5 @min-[240px]:h-3 @min-[240px]:w-3 rounded-full border border-[#252522]/30 ring-1 ring-[#F7F6F3]"
                  style={{ backgroundColor: color.hex }}
                />
              ))}
            </div>
            <span className="hidden @min-[210px]:inline text-[10px] uppercase tracking-[0.12em] text-[#888780]">
              {product.available_colors.length}{" "}
              {product.available_colors.length === 1 ? "Colour" : "Colours"}
            </span>
          </div>
        ) : null}
      </Link>
    </div>
  );
}
