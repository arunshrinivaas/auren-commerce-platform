"use client";

import { X } from "lucide-react";
import Link from "next/link";
import React from "react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import { useDiscovery } from "@/hooks/useDiscovery";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";

interface RecentlyViewedSectionProps {
  excludeProductId?: string;
  title?: string;
}

export function RecentlyViewedSection({
  excludeProductId,
  title = "Recently Viewed",
}: RecentlyViewedSectionProps) {
  const { recentlyViewed, loading, removeViewed, clearViewed } = useDiscovery();

  const items = (recentlyViewed?.items ?? []).filter(
    (item) => item.product_id !== excludeProductId
  );

  if (loading) {
    return null;
  }

  return (
    <section
      data-testid="recently-viewed-section"
      className="mt-16 border-t border-[#EAE8E2] pt-10"
    >
      <div className="flex items-end justify-between gap-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Your Browsing History
          </p>
          <h2 className="mt-1 text-xl font-medium text-[#111111]">{title}</h2>
        </div>
        {items.length > 0 ? (
          <button
            type="button"
            data-testid="clear-recently-viewed"
            onClick={() => void clearViewed()}
            className="text-[11px] uppercase tracking-[0.14em] text-[#888780] underline-offset-4 hover:text-[#111111] hover:underline"
          >
            Clear History
          </button>
        ) : null}
      </div>

      {items.length === 0 ? (
        <p
          data-testid="recently-viewed-empty"
          className="mt-6 border border-[#EAE8E2] px-5 py-8 text-center text-xs text-[#888780]"
        >
          No recently viewed pieces yet. Products you explore will appear here.
        </p>
      ) : (
        <div className="mt-6 grid grid-cols-2 gap-5 sm:grid-cols-3 lg:grid-cols-5">
          {items.slice(0, 10).map((item) => {
            const img = item.is_coming_soon
              ? (item.primary_image_path ?? null)
              : getProductPrimaryImage(item.slug, item.primary_image_path);

            return (
              <div
                key={item.product_id}
                data-testid={`recently-viewed-item-${item.slug}`}
                className="group relative"
              >
                <button
                  type="button"
                  onClick={() => void removeViewed(item.product_id)}
                  aria-label={`Remove ${item.name} from recently viewed`}
                  className="absolute top-2 right-2 z-10 flex h-6 w-6 items-center justify-center border border-[#252522]/15 bg-[#F7F6F3]/90 text-[#888780] hover:text-[#111111]"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
                <Link href={`/products/${item.slug}`} className="block">
                  <div className="relative overflow-hidden">
                    <MediaFrame
                      imagePath={img}
                      alt={item.primary_image_alt || item.name}
                      label={item.category_name}
                      sublabel={item.name}
                      aspectClass="aspect-[3/4] w-full"
                    />
                    {item.is_coming_soon || !item.in_stock ? (
                      <span className="pointer-events-none absolute bottom-2 left-2 border border-[#252522]/20 bg-[#F7F6F3]/95 px-2 py-0.5 text-[9px] uppercase tracking-[0.14em] text-[#252522]">
                        By Enquiry
                      </span>
                    ) : null}
                  </div>
                  <p className="mt-2.5 truncate text-xs font-medium text-[#111111] group-hover:text-[#792F36]">
                    {item.name}
                  </p>
                  <p className="mt-0.5 text-xs text-[#888780]">
                    {formatINR(item.price_paise)}
                  </p>
                </Link>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
