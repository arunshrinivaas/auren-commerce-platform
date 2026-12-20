"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import type {
  ProductAttributeProvenance,
  ProductIntelligenceResponse,
} from "@/types/commerce";

const PROVENANCE_BADGES: Record<
  ProductAttributeProvenance,
  { label: string; className: string }
> = {
  VERIFIED_PRODUCT_DATA: {
    label: "Verified Data",
    className: "border-[#2E6F40]/30 bg-[#F2F7F3] text-[#1E4D2B]",
  },
  BRAND_EDITORIAL: {
    label: "Brand Editorial",
    className: "border-[#252522]/25 bg-[#FAF8F4] text-[#252522]",
  },
  ESTIMATED_PROPOSED: {
    label: "Proposed Concept",
    className: "border-[#8C6D1F]/30 bg-[#FFFDF7] text-[#6B5215]",
  },
  MISSING_UNCONFIRMED: {
    label: "Unconfirmed",
    className: "border-[#792F36]/25 bg-[#FDF5F5] text-[#792F36]",
  },
};

export function ProductIntelligencePanel({
  productSlug,
}: {
  productSlug: string;
}) {
  const [intel, setIntel] = useState<ProductIntelligenceResponse | null>(null);

  useEffect(() => {
    let active = true;
    commerceApi
      .getProductIntelligence(productSlug)
      .then((res) => {
        if (active) setIntel(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [productSlug]);

  if (!intel) return null;

  return (
    <section
      data-testid="product-intelligence-panel"
      className="mt-14 border-t border-[#EAE8E2] pt-10 space-y-8"
    >
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Product Intelligence &amp; Provenance
          </p>
          <h2 className="mt-1 font-serif text-2xl text-[#111111]">
            Specification &amp; Care Dossier
          </h2>
        </div>
        <div className="flex flex-wrap gap-2 text-[10px] uppercase tracking-[0.12em]">
          <span className="border border-[#2E6F40]/30 bg-[#F2F7F3] px-2 py-0.5 text-[#1E4D2B]">
            {intel.provenance_summary.verified_product_data} Verified
          </span>
          <span className="border border-[#252522]/20 bg-[#FAF8F4] px-2 py-0.5 text-[#252522]">
            {intel.provenance_summary.brand_editorial} Editorial
          </span>
          {intel.provenance_summary.missing_unconfirmed > 0 ? (
            <span className="border border-[#792F36]/25 bg-[#FDF5F5] px-2 py-0.5 text-[#792F36]">
              {intel.provenance_summary.missing_unconfirmed} Unconfirmed
            </span>
          ) : null}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {intel.attributes.map((attr) => {
          const badge = PROVENANCE_BADGES[attr.provenance];
          return (
            <div
              key={attr.key}
              className="border border-[#EAE8E2] bg-[#FAF8F4]/60 p-4 space-y-2 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <p className="font-medium uppercase tracking-[0.12em] text-[#111111]">
                  {attr.label}
                </p>
                <span
                  className={`border px-1.5 py-0.5 text-[9px] uppercase tracking-[0.12em] ${badge.className}`}
                >
                  {badge.label}
                </span>
              </div>
              <p className="leading-relaxed text-[#252522]">
                {attr.value || attr.note || "Not confirmed by manufacturer."}
              </p>
            </div>
          );
        })}
      </div>

      {/* Occasion & Styling Compatibility */}
      <div className="border border-[#EAE8E2] bg-white p-4 text-xs space-y-2">
        <p className="font-medium uppercase tracking-[0.14em] text-[#111111]">
          Occasions &amp; Styling Compatibility
        </p>
        <p className="text-[#5C5952]">{intel.styling_notes}</p>
        <div className="flex flex-wrap gap-1.5">
          {intel.occasions_and_seasons.map((occ) => (
            <span
              key={occ}
              className="border border-[#252522]/20 px-2.5 py-0.5 text-[10px] uppercase tracking-[0.12em] text-[#252522]"
            >
              {occ}
            </span>
          ))}
        </div>
      </div>

      {/* Related Compatible Products */}
      {intel.related_products.length > 0 ? (
        <div className="space-y-3">
          <p className="text-[11px] font-medium uppercase tracking-[0.16em] text-[#5C5952]">
            Compatible Catalogue Pieces
          </p>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {intel.related_products.map((rp) => (
              <Link
                key={rp.id}
                href={`/products/${rp.slug}`}
                className="border border-[#EAE8E2] bg-white p-3.5 text-xs space-y-1.5 hover:border-[#111111]"
              >
                <p className="text-[10px] uppercase tracking-[0.12em] text-[#888780]">
                  {rp.category} · {rp.is_purchasable ? "Ready to Ship" : "By Enquiry"}
                </p>
                <p className="font-medium text-[#111111]">{rp.name}</p>
                <p className="text-[#252522]">{formatINR(rp.price_paise)}</p>
                <p className="text-[11px] text-[#5C5952]">{rp.compatibility_reason}</p>
              </Link>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  );
}
