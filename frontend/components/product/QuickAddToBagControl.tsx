"use client";

import React, { useEffect, useState } from "react";

import { useCart } from "@/hooks/useCart";
import { ApiClientError, commerceApi } from "@/lib/api-client";
import type { ProductVariant } from "@/types/commerce";

interface QuickAddToBagControlProps {
  productSlug: string;
  isPurchasable?: boolean;
  isComingSoon?: boolean;
}

export function QuickAddToBagControl({
  productSlug,
  isPurchasable = true,
  isComingSoon = false,
}: QuickAddToBagControlProps) {
  const { addItem } = useCart();
  const [variants, setVariants] = useState<ProductVariant[]>([]);
  const [loadedSlug, setLoadedSlug] = useState<string | null>(null);
  const [selectedVariantId, setSelectedVariantId] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const eligible = isPurchasable && !isComingSoon;
  const loadingVariants = eligible && loadedSlug !== productSlug;

  useEffect(() => {
    if (!eligible) return;
    let active = true;
    commerceApi
      .getProduct(productSlug)
      .then((detail) => {
        if (!active) return;
        setVariants(detail.variants);
        setLoadedSlug(productSlug);
      })
      .catch(() => {
        if (active) {
          setVariants([]);
          setLoadedSlug(productSlug);
        }
      });
    return () => {
      active = false;
    };
  }, [eligible, productSlug]);

  if (!eligible) {
    return (
      <p
        data-testid={`quick-add-enquiry-${productSlug}`}
        className="text-[11px] uppercase tracking-[0.12em] text-[#888780]"
      >
        Available by client enquiry
      </p>
    );
  }

  const inStockVariants = variants.filter((v) => v.in_stock);

  async function handleAdd() {
    if (!selectedVariantId || submitting) return;
    setSubmitting(true);
    setError(null);
    setFeedback(null);
    try {
      await addItem(selectedVariantId, 1);
      setFeedback("Added to Bag");
    } catch (err) {
      setError(
        err instanceof ApiClientError || err instanceof Error
          ? err.message
          : "Unable to add item to bag."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div
      data-testid={`quick-add-control-${productSlug}`}
      className="space-y-2"
    >
      <div className="flex items-center gap-2">
        <select
          aria-label={`Select size for ${productSlug}`}
          data-testid={`quick-add-select-${productSlug}`}
          value={selectedVariantId}
          disabled={loadingVariants || variants.length === 0}
          onChange={(e) => {
            setSelectedVariantId(e.target.value);
            setFeedback(null);
            setError(null);
          }}
          className="min-w-0 flex-1 border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2 text-[11px] text-[#252522] focus:border-[#111111] focus:outline-none disabled:opacity-60"
        >
          <option value="">
            {loadingVariants
              ? "Loading sizes..."
              : inStockVariants.length === 0
                ? "Out of stock"
                : "Select size / colour"}
          </option>
          {variants.map((v) => (
            <option key={v.id} value={v.id} disabled={!v.in_stock}>
              {v.color_name} · {v.size}
              {!v.in_stock ? " (Out of stock)" : ""}
            </option>
          ))}
        </select>

        <button
          type="button"
          disabled={!selectedVariantId || submitting}
          onClick={() => void handleAdd()}
          data-testid={`quick-add-btn-${productSlug}`}
          className="shrink-0 border border-[#111111] bg-[#111111] px-3 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3] transition-colors hover:bg-[#792F36] disabled:cursor-not-allowed disabled:border-[#EAE8E2] disabled:bg-[#EAE8E2] disabled:text-[#888780]"
        >
          {submitting ? "Adding..." : "Add to Bag"}
        </button>
      </div>

      {feedback ? (
        <p
          role="status"
          data-testid={`quick-add-success-${productSlug}`}
          className="text-[11px] font-medium text-[#252522]"
        >
          {feedback}
        </p>
      ) : null}
      {error ? (
        <p
          role="alert"
          data-testid={`quick-add-error-${productSlug}`}
          className="text-[11px] text-[#792F36]"
        >
          {error}
        </p>
      ) : null}
    </div>
  );
}
