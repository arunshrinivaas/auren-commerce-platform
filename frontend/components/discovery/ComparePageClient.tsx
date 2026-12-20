"use client";

import { ArrowLeftRight, X } from "lucide-react";
import Link from "next/link";
import React, { useState } from "react";

import { RecentlyViewedSection } from "@/components/discovery/RecentlyViewedSection";
import { QuickAddToBagControl } from "@/components/product/QuickAddToBagControl";
import { EditorialSkeleton } from "@/components/shared/EditorialSkeleton";
import { MediaFrame } from "@/components/shared/MediaFrame";
import { useDiscovery } from "@/hooks/useDiscovery";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";

export function ComparePageClient() {
  const { comparison, loading, error, removeCompare, clearCompare } =
    useDiscovery();
  const [highlightOnlyDiffs, setHighlightOnlyDiffs] = useState(false);

  const items = comparison?.items ?? [];
  const rows = comparison?.rows ?? [];
  const visibleRows = highlightOnlyDiffs
    ? rows.filter((r) => r.has_differences)
    : rows;

  return (
    <div className="auren-container auren-page-py">
      <div className="flex flex-col gap-4 border-b border-[#EAE8E2] pb-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Side-by-Side Specification
          </p>
          <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
            Product Comparison
          </h1>
        </div>

        {items.length > 0 ? (
          <div className="flex flex-wrap items-center gap-4">
            <label className="flex items-center gap-2 text-xs text-[#252522] cursor-pointer">
              <input
                type="checkbox"
                checked={highlightOnlyDiffs}
                onChange={(e) => setHighlightOnlyDiffs(e.target.checked)}
                className="h-3.5 w-3.5 accent-[#111111]"
              />
              <span>Show differences only</span>
            </label>
            <button
              type="button"
              data-testid="compare-clear-all"
              onClick={() => void clearCompare()}
              className="border border-[#252522]/25 px-3.5 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#252522] hover:border-[#111111]"
            >
              Clear All ({items.length}/{comparison?.max_items ?? 4})
            </button>
          </div>
        ) : null}
      </div>

      {error ? (
        <div
          role="alert"
          className="mt-6 border border-[#792F36]/30 bg-[#792F36]/5 px-4 py-3 text-xs text-[#792F36]"
        >
          {error}
        </div>
      ) : null}

      {loading ? (
        <EditorialSkeleton variant="table" label="Loading comparison" />
      ) : items.length === 0 ? (
        <div
          data-testid="compare-empty-state"
          className="mt-8 border border-[#EAE8E2] px-6 py-16 text-center"
        >
          <ArrowLeftRight className="mx-auto h-6 w-6 text-[#888780] stroke-[1.25]" />
          <p className="mt-4 text-sm font-medium text-[#111111]">
            No products selected for comparison.
          </p>
          <p className="mt-1.5 text-xs text-[#888780]">
            Select up to four garments, footwear, Form pieces, Rituals, or accessories to compare specifications side by side.
          </p>
          <Link
            href="/shop"
            className="mt-6 inline-block border border-[#111111] bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
          >
            Explore Catalogue
          </Link>
        </div>
      ) : (
        <div className="mt-8 overflow-x-auto border border-[#EAE8E2]">
          <table
            data-testid="compare-table"
            className="w-full min-w-[640px] border-collapse text-left text-xs"
          >
            <thead>
              <tr className="border-b border-[#EAE8E2] bg-[#F7F6F3]">
                <th className="w-44 align-bottom p-4 text-[10px] font-medium uppercase tracking-[0.16em] text-[#888780]">
                  {comparison?.department_mode &&
                  comparison.department_mode !== "mixed"
                    ? `${comparison.department_mode} Specs`
                    : "Specifications"}
                </th>
                {items.map((item) => {
                  const img = item.is_coming_soon
                    ? (item.primary_image_path ?? null)
                    : getProductPrimaryImage(
                        item.slug,
                        item.primary_image_path
                      );
                  return (
                    <th
                      key={item.product_id}
                      data-testid={`compare-col-${item.slug}`}
                      className="min-w-[200px] border-l border-[#EAE8E2] p-4 align-top font-normal"
                    >
                      <div className="relative">
                        <button
                          type="button"
                          onClick={() => void removeCompare(item.product_id)}
                          aria-label={`Remove ${item.name} from comparison`}
                          data-testid={`compare-remove-${item.slug}`}
                          className="absolute top-2 right-2 z-10 flex h-7 w-7 items-center justify-center border border-[#252522]/15 bg-[#F7F6F3]/95 text-[#252522] hover:border-[#111111]"
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                        <Link href={`/products/${item.slug}`} className="block">
                          <MediaFrame
                            imagePath={img}
                            alt={item.primary_image_alt || item.name}
                            label={item.category_name}
                            sublabel={item.name}
                            aspectClass="aspect-[3/4] max-h-[260px] w-full"
                          />
                        </Link>
                      </div>
                      <div className="mt-3 space-y-1">
                        <Link
                          href={`/products/${item.slug}`}
                          className="block text-sm font-medium text-[#111111] hover:text-[#792F36]"
                        >
                          {item.name}
                        </Link>
                        <p className="text-xs font-medium text-[#252522]">
                          {formatINR(item.price_paise)}
                        </p>
                        {item.is_coming_soon || !item.in_stock ? (
                          <span className="inline-block border border-[#252522]/20 px-2 py-0.5 text-[10px] uppercase tracking-[0.12em] text-[#252522]">
                            By Enquiry
                          </span>
                        ) : (
                          <div className="pt-2">
                            <QuickAddToBagControl
                              productSlug={item.slug}
                              isPurchasable={!item.is_coming_soon && item.in_stock}
                              isComingSoon={Boolean(item.is_coming_soon)}
                            />
                          </div>
                        )}
                      </div>
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EAE8E2]">
              {visibleRows.map((row) => (
                <tr
                  key={row.key}
                  data-testid={`compare-row-${row.key}`}
                  className={
                    row.has_differences
                      ? "bg-[#EAE8E2]/30"
                      : "bg-[#F7F6F3]"
                  }
                >
                  <td className="p-4 font-medium uppercase tracking-[0.12em] text-[#111111]">
                    <div className="flex items-center justify-between gap-2">
                      <span>{row.label}</span>
                      {row.has_differences ? (
                        <span className="text-[9px] uppercase tracking-[0.12em] text-[#792F36]">
                          Differs
                        </span>
                      ) : null}
                    </div>
                  </td>
                  {items.map((item) => (
                    <td
                      key={`${row.key}-${item.product_id}`}
                      className="border-l border-[#EAE8E2] p-4 leading-relaxed text-[#252522]"
                    >
                      {row.values[item.product_id] || "Not specified"}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {items.length > 0 ? (
        <div
          className="mt-6 border border-[#EAE8E2] bg-[#F7F6F3] p-4 text-xs text-[#252522]"
          data-testid="compare-fit-summary"
        >
          <p className="font-semibold uppercase tracking-[0.14em] text-[#111111]">
            Verified Sizing &amp; Availability Summary
          </p>
          <ul className="mt-2 space-y-1">
            {items.map((item) => (
              <li key={item.product_id}>
                <span className="font-medium text-[#111111]">{item.name}:</span>{" "}
                {item.available_sizes.length > 0
                  ? `Sizes ${item.available_sizes.join(", ")}`
                  : "One Size / Standard"}{" "}
                · {item.availability_label}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      <RecentlyViewedSection />
    </div>
  );
}
