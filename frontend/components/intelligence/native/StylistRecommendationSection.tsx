"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import { commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";
import type { PersonalisedProduct } from "@/types/commerce";

interface StylistRecommendationSectionProps {
  department?: string;
  category?: string;
}

export function StylistRecommendationSection({
  department,
  category,
}: StylistRecommendationSectionProps) {
  const [items, setItems] = useState<PersonalisedProduct[]>([]);
  const [isPersonalised, setIsPersonalised] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const res = await commerceApi.getPersonalisedRecommendations({
          department: department || undefined,
          category: category || undefined,
          limit: 4,
        });
        if (!cancelled) {
          setItems(res.items);
          setIsPersonalised(res.is_personalised);
        }
      } catch {
        if (!cancelled) setItems([]);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [department, category]);

  if (items.length === 0) return null;

  return (
    <section
      className="mt-12 border-t border-[#EAE8E2] pt-10"
      data-testid="stylist-recommendation-section"
    >
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            {isPersonalised ? "Tailored Selection" : "Editorial Selection"}
          </p>
          <h2 className="mt-1 text-lg font-medium text-[#111111]">
            Recommended for Your Style
          </h2>
        </div>
        <div className="flex items-center gap-4">
          <Link
            href="/account/preferences"
            className="text-[11px] uppercase tracking-[0.14em] text-[#888780] underline underline-offset-4 hover:text-[#111111]"
          >
            Style Preferences
          </Link>
          <Link
            href="/account/wardrobe"
            className="text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111] underline underline-offset-4 hover:text-[#792F36]"
          >
            Style with My Wardrobe
          </Link>
        </div>
      </div>

      <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-4 sm:gap-6">
        {items.map((item) => (
          <Link
            key={item.product_id}
            href={`/products/${item.slug}`}
            className="group block border border-[#EAE8E2] bg-white p-2.5 transition-colors hover:border-[#111111]"
          >
            <MediaFrame
              imagePath={getProductPrimaryImage(
                item.slug,
                item.primary_image_path ?? null
              )}
              alt={item.name}
              aspectClass="aspect-[3/4]"
            />
            <p className="mt-2.5 truncate text-xs font-medium text-[#111111] group-hover:text-[#792F36]">
              {item.name}
            </p>
            <p className="mt-0.5 text-xs text-[#888780]">
              {formatINR(item.price_paise)}
            </p>
            <p className="mt-1 line-clamp-1 text-[10px] text-[#5A5852]">
              {item.explanation}
            </p>
          </Link>
        ))}
      </div>
    </section>
  );
}
