"use client";

import React, { useEffect, useMemo, useState } from "react";

import { RecentlyViewedSection } from "@/components/discovery/RecentlyViewedSection";
import { CompleteTheLook } from "@/components/intelligence/native/CompleteTheLook";
import { ProductGallery } from "@/components/product/ProductGallery";
import { ProductIntelligencePanel } from "@/components/product/ProductIntelligencePanel";
import { ProductPurchasePanel } from "@/components/product/ProductPurchasePanel";
import { useDiscovery } from "@/hooks/useDiscovery";
import { getProductGalleryForColor } from "@/lib/media-assets";
import type { ProductDetail, ProductVariant } from "@/types/commerce";

interface ProductDetailViewProps {
  product: ProductDetail;
}

export function ProductDetailView({ product }: ProductDetailViewProps) {
  const { recordView } = useDiscovery();
  const colors = product.available_colors;

  useEffect(() => {
    void recordView(product.id);
  }, [product.id, recordView]);
  const [selectedColor, setSelectedColor] = useState<string>(
    colors[0]?.name || ""
  );
  // Do not implicitly select a size when multiple sizes exist; require explicit customer choice.
  const [selectedSize, setSelectedSize] = useState<string>("");

  const variantsForColor = useMemo(
    () =>
      product.variants.filter((v) =>
        selectedColor ? v.color_name === selectedColor : true
      ),
    [product.variants, selectedColor]
  );

  const activeVariant: ProductVariant | null = useMemo(() => {
    if (!selectedSize) return null;
    return variantsForColor.find((v) => v.size === selectedSize) || null;
  }, [variantsForColor, selectedSize]);

  const selectedColorObj = useMemo(
    () => colors.find((c) => c.name === selectedColor) || null,
    [colors, selectedColor]
  );

  const galleryResult = useMemo(() => {
    if (product.is_coming_soon) {
      const conceptImages = product.images
        .filter((img) => Boolean(img.image_path))
        .map((img, idx) => ({
          ...img,
          view_label: idx === 0 ? "Studio Reference" : `View ${idx + 1}`,
        }));
      return {
        images: conceptImages,
        referenceImages: conceptImages,
        isColorMatched: conceptImages.length > 0,
        photographedColor: null,
      };
    }
    return getProductGalleryForColor(
      product.slug,
      product.name,
      selectedColor,
      product.images
    );
  }, [product.is_coming_soon, product.slug, product.name, selectedColor, product.images]);

  function handleColorChange(colorName: string) {
    setSelectedColor(colorName);
    // Invalidate previously selected size if unavailable or out of stock in the new colour.
    if (selectedSize) {
      const matching = product.variants.find(
        (v) => v.color_name === colorName && v.size === selectedSize && v.in_stock
      );
      if (!matching) {
        setSelectedSize("");
      }
    }
  }

  return (
    <>
    <div className="grid grid-cols-1 gap-[clamp(1.5rem,3vw,3.75rem)] lg:grid-cols-12">
      {/* Left: Variant-Driven Product Gallery */}
      <div className="min-w-0 lg:col-span-7">
        <ProductGallery
          key={selectedColor}
          images={galleryResult.images}
          referenceImages={galleryResult.referenceImages}
          isColorMatched={galleryResult.isColorMatched}
          isComingSoon={Boolean(product.is_coming_soon)}
          categoryName={product.category_name}
          selectedColor={selectedColor}
          selectedColorHex={selectedColorObj?.hex || "#252522"}
          photographedColor={galleryResult.photographedColor}
          productName={product.name}
        />
      </div>

      {/* Right: Sticky Purchase & Specification Panel */}
      <div className="min-w-0 lg:col-span-5">
        <div className="lg:sticky lg:top-24">
          <ProductPurchasePanel
            product={product}
            selectedColor={selectedColor}
            selectedSize={selectedSize}
            variantsForColor={variantsForColor}
            activeVariant={activeVariant}
            onColorChange={handleColorChange}
            onSizeChange={setSelectedSize}
          />
        </div>
      </div>
    </div>

    <CompleteTheLook
      anchorProductId={product.id}
      anchorProductName={product.name}
      anchorCategorySlug={product.category_slug}
    />

    <ProductIntelligencePanel productSlug={product.slug} />

    <RecentlyViewedSection excludeProductId={product.id} />
    </>
  );
}
