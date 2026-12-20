"use client";

import { ChevronDown, Minus, Plus, Ruler } from "lucide-react";
import Link from "next/link";
import React, { useRef, useState } from "react";

import { FitRecommendationPanel } from "@/components/intelligence/native/FitRecommendationPanel";
import { ColourNotesPanel } from "@/components/product/ColourNotesPanel";
import { CompareButton } from "@/components/product/CompareButton";
import { FindYourFitDrawer } from "@/components/product/FindYourFitDrawer";
import { WishlistButton } from "@/components/product/WishlistButton";
import { useCart } from "@/hooks/useCart";
import { commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import type { ProductDetail, ProductVariant } from "@/types/commerce";

interface ProductPurchasePanelProps {
  product: ProductDetail;
  selectedColor: string;
  selectedSize: string;
  variantsForColor: ProductVariant[];
  activeVariant: ProductVariant | null;
  onColorChange: (colorName: string) => void;
  onSizeChange: (size: string) => void;
}

export function ProductPurchasePanel({
  product,
  selectedColor,
  selectedSize,
  variantsForColor,
  activeVariant,
  onColorChange,
  onSizeChange,
}: ProductPurchasePanelProps) {
  const { addItem, isMutating, error, clearError } = useCart();

  const [quantity, setQuantity] = useState<number>(1);
  const [openAccordion, setOpenAccordion] = useState<string>("fabric");
  const [fitDrawerOpen, setFitDrawerOpen] = useState<boolean>(false);
  const [enquiryOpen, setEnquiryOpen] = useState<boolean>(false);
  const [enquiryName, setEnquiryName] = useState<string>("");
  const [enquiryEmail, setEnquiryEmail] = useState<string>("");
  const [enquiryMessage, setEnquiryMessage] = useState<string>("");
  const [enquiryConsent, setEnquiryConsent] = useState<boolean>(false);
  const [enquirySubmitting, setEnquirySubmitting] = useState<boolean>(false);
  const [enquirySuccess, setEnquirySuccess] = useState<string | null>(null);
  const [enquiryError, setEnquiryError] = useState<string | null>(null);
  const isSubmittingRef = useRef<boolean>(false);

  const isComingSoon = Boolean(product.is_coming_soon);
  const colors = product.available_colors;
  const displayPrice =
    activeVariant?.effective_price_paise ?? product.price_paise;
  const maxStock = activeVariant?.stock_quantity ?? 0;
  const inStock = !isComingSoon && Boolean(activeVariant?.in_stock && maxStock > 0);
  const hasSelectedRequiredOptions = Boolean(
    (colors.length === 0 || selectedColor) && selectedSize && activeVariant
  );

  function handleColorSelect(colorName: string) {
    clearError();
    setQuantity(1);
    onColorChange(colorName);
  }

  function handleSizeSelect(size: string) {
    clearError();
    setQuantity(1);
    onSizeChange(size);
  }

  async function handleAddToBag() {
    if (!hasSelectedRequiredOptions || !activeVariant || !inStock) return;
    if (isSubmittingRef.current || isMutating) return;
    isSubmittingRef.current = true;
    try {
      await addItem(activeVariant.id, quantity);
    } finally {
      isSubmittingRef.current = false;
    }
  }

  return (
    <div
      className="@container space-y-6 @min-[420px]:space-y-7"
      data-testid="purchase-panel"
      data-selected-color={selectedColor}
      data-selected-size={selectedSize}
      data-selected-variant-id={activeVariant?.id || ""}
    >
      <div className="border-b border-[#EAE8E2] pb-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            {product.department_name ? `${product.department_name} · ` : ""}
            {product.category_name}
            {product.collection_name ? ` · ${product.collection_name}` : ""}
          </p>
          {isComingSoon ? (
            <span
              data-testid="pdp-unavailable-badge"
              className="border border-[#252522]/25 bg-[#EAE8E2] px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-[0.16em] text-[#252522]"
            >
              By Enquiry
            </span>
          ) : null}
        </div>
        <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
          {product.name}
        </h1>
        <p className="mt-1.5 text-sm text-[#888780]">{product.subtitle}</p>
        <p className="mt-4 text-xl font-medium text-[#111111]">
          {formatINR(displayPrice)}
        </p>
      </div>

      <p className="text-sm leading-relaxed text-[#252522]">
        {product.description}
      </p>

      {/* Colour Selection */}
      {colors.length > 0 ? (
        <div>
          <div className="flex items-center justify-between text-xs">
            <span className="uppercase tracking-[0.14em] text-[#888780]">
              Colour
            </span>
            <span className="font-medium text-[#111111]">{selectedColor}</span>
          </div>
          <div className="mt-3 flex flex-wrap gap-2.5">
            {colors.map((c) => {
              const active = c.name === selectedColor;
              return (
                <button
                  key={c.name}
                  type="button"
                  onClick={() => handleColorSelect(c.name)}
                  aria-label={`Select colour ${c.name}`}
                  aria-pressed={active}
                  className={`flex items-center gap-2 border px-3 py-2 text-xs transition-colors ${
                    active
                      ? "border-[#111111] bg-[#EAE8E2]/60 text-[#111111]"
                      : "border-[#252522]/20 text-[#252522] hover:border-[#252522]"
                  }`}
                >
                  <span
                    className="h-3 w-3 rounded-full border border-[#252522]/30"
                    style={{ backgroundColor: c.hex }}
                  />
                  <span>{c.name}</span>
                </button>
              );
            })}
          </div>
        </div>
      ) : null}

      {/* Size / Edition Selection */}
      <div>
        <div className="flex items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-3">
            <span className="uppercase tracking-[0.14em] text-[#888780]">
              Size
            </span>
            <button
              type="button"
              data-testid="open-size-guide"
              onClick={() => setFitDrawerOpen(true)}
              className="inline-flex items-center gap-1 text-[11px] uppercase tracking-[0.12em] text-[#111111] underline underline-offset-4 hover:text-[#792F36]"
            >
              <Ruler className="h-3 w-3" />
              <span>Size Guide</span>
            </button>
          </div>
          <span className="text-[#888780] text-right">
            {isComingSoon
              ? "Available by enquiry"
              : activeVariant
                ? inStock
                  ? `${maxStock} available (${activeVariant.sku})`
                  : `Out of stock (${activeVariant.sku})`
                : "Select a size"}
          </span>
        </div>
        <div className="mt-3 grid grid-cols-4 gap-2 @min-[380px]:grid-cols-5">
          {variantsForColor.map((variant) => {
            const active = variant.size === selectedSize;
            const disabled = !isComingSoon && !variant.in_stock;
            return (
              <button
                key={variant.id}
                type="button"
                disabled={disabled}
                onClick={() => handleSizeSelect(variant.size)}
                aria-pressed={active}
                aria-label={`Select size ${variant.size}`}
                className={`border py-2.5 text-xs font-medium uppercase tracking-[0.1em] transition-colors ${
                  disabled
                    ? "cursor-not-allowed border-[#EAE8E2] bg-[#EAE8E2]/40 text-[#888780]/60 line-through"
                    : active
                      ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                      : "border-[#252522]/25 bg-transparent text-[#252522] hover:border-[#111111]"
                }`}
              >
                {variant.size}
              </button>
            );
          })}
        </div>
      </div>

      <FitRecommendationPanel
        productId={product.id}
        productSlug={product.slug}
        availableSizes={variantsForColor.map((v) => v.size)}
        onSelectRecommendedSize={(size) => handleSizeSelect(size)}
        onOpenDetailedGuide={() => setFitDrawerOpen(true)}
      />

      <ColourNotesPanel
        selectedColor={selectedColor}
        availableColors={colors.map((c) => c.name)}
        onSelectColor={(c) => handleColorSelect(c)}
      />

      <Link
        href={`/intelligence/tryon?product=${encodeURIComponent(product.slug)}`}
        data-testid="pdp-tryon-link"
        className="block w-full border border-[#111111] bg-[#FAF8F4] py-2.5 text-center text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-white"
      >
        3D Virtual Try-On &amp; Fit Preview
      </Link>

      {/* Quantity & Add to Bag (By-enquiry workflow when unfulfilled) */}
      {isComingSoon ? (
        <div
          data-testid="unavailable-panel"
          className="space-y-3 pt-1"
        >
          <button
            type="button"
            data-testid="enquire-button"
            onClick={() => {
              setEnquiryOpen((v) => !v);
              setEnquiryError(null);
            }}
            className="w-full border border-[#111111] bg-[#111111] py-3.5 text-xs font-medium uppercase tracking-[0.18em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
          >
            Enquire about this piece
          </button>
          <p className="text-xs leading-relaxed text-[#888780]">
            Available by client enquiry. Our advisors will confirm fabric, sizing, and current availability upon request.
          </p>

          {enquirySuccess ? (
            <div
              data-testid="enquiry-success"
              className="border border-[#252522]/25 bg-[#EAE8E2]/60 p-3.5 text-xs text-[#111111]"
            >
              {enquirySuccess}
            </div>
          ) : null}

          {enquiryOpen ? (
            <form
              data-testid="enquiry-form"
              onSubmit={async (e) => {
                e.preventDefault();
                setEnquiryError(null);
                setEnquirySuccess(null);
                if (!enquiryConsent) {
                  setEnquiryError("Please confirm contact consent before submitting.");
                  return;
                }
                setEnquirySubmitting(true);
                try {
                  await commerceApi.submitProductEnquiry(product.slug, {
                    variant_id: activeVariant?.id ?? null,
                    customer_name: enquiryName,
                    customer_email: enquiryEmail,
                    message: enquiryMessage,
                    consent_granted: enquiryConsent,
                  });
                  setEnquirySuccess(
                    "Your enquiry has been recorded. A client advisor will follow up with availability details."
                  );
                  setEnquiryOpen(false);
                  setEnquiryMessage("");
                } catch (err) {
                  setEnquiryError(
                    err instanceof Error ? err.message : "Could not submit enquiry."
                  );
                } finally {
                  setEnquirySubmitting(false);
                }
              }}
              className="space-y-3 border border-[#EAE8E2] bg-[#EAE8E2]/30 p-4"
            >
              {enquiryError ? (
                <p role="alert" className="text-xs text-[#792F36]">
                  {enquiryError}
                </p>
              ) : null}
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                  Full Name *
                </label>
                <input
                  type="text"
                  required
                  value={enquiryName}
                  onChange={(e) => setEnquiryName(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs text-[#111111]"
                />
              </div>
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                  Email Address *
                </label>
                <input
                  type="email"
                  required
                  value={enquiryEmail}
                  onChange={(e) => setEnquiryEmail(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs text-[#111111]"
                />
              </div>
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                  Sizing or Fabric Note
                </label>
                <textarea
                  rows={2}
                  value={enquiryMessage}
                  onChange={(e) => setEnquiryMessage(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs text-[#111111]"
                />
              </div>
              <label className="flex items-start gap-2 text-[11px] leading-relaxed text-[#252522]">
                <input
                  type="checkbox"
                  checked={enquiryConsent}
                  onChange={(e) => setEnquiryConsent(e.target.checked)}
                  className="mt-0.5"
                />
                <span>
                  I consent to AUREN contacting me regarding availability for this piece.
                </span>
              </label>
              <button
                type="submit"
                disabled={enquirySubmitting}
                className="w-full border border-[#111111] bg-[#111111] py-2.5 text-[11px] font-medium uppercase tracking-[0.16em] text-[#F7F6F3] disabled:opacity-50"
              >
                {enquirySubmitting ? "Submitting..." : "Submit Enquiry"}
              </button>
            </form>
          ) : null}
        </div>
      ) : (
        <div className="space-y-3 pt-1">
          <div className="flex gap-3">
            <div className="flex items-center border border-[#252522]/25">
              <button
                type="button"
                disabled={!inStock || quantity <= 1}
                onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                aria-label="Decrease quantity"
                className="px-3 py-3 text-[#252522] hover:bg-[#EAE8E2] disabled:opacity-40"
              >
                <Minus className="h-3.5 w-3.5" />
              </button>
              <span
                data-testid="selected-quantity"
                className="w-10 text-center text-xs font-medium text-[#111111]"
              >
                {quantity}
              </span>
              <button
                type="button"
                disabled={!inStock || quantity >= maxStock}
                onClick={() => setQuantity((q) => Math.min(maxStock, q + 1))}
                aria-label="Increase quantity"
                className="px-3 py-3 text-[#252522] hover:bg-[#EAE8E2] disabled:opacity-40"
              >
                <Plus className="h-3.5 w-3.5" />
              </button>
            </div>

            <button
              type="button"
              disabled={!hasSelectedRequiredOptions || !inStock || isMutating}
              onClick={handleAddToBag}
              className="flex-1 border border-[#111111] bg-[#111111] py-3.5 text-xs font-medium uppercase tracking-[0.18em] text-[#F7F6F3] transition-colors hover:bg-[#252522] disabled:cursor-not-allowed disabled:border-[#EAE8E2] disabled:bg-[#EAE8E2] disabled:text-[#888780]"
            >
              {!selectedSize
                ? "Select Size"
                : !inStock
                  ? "Out of Stock"
                  : isMutating
                    ? "Adding..."
                    : "Add to Bag"}
            </button>
          </div>

          {error ? (
            <p role="alert" className="text-xs text-[#792F36]">
              {error}
            </p>
          ) : null}
        </div>
      )}

      <WishlistButton
        productId={product.id}
        productSlug={product.slug}
        productName={product.name}
        variant="button"
      />
      <CompareButton
        productId={product.id}
        productSlug={product.slug}
        productName={product.name}
        variant="button"
      />

      {/* Product Specification Accordions */}
      <div className="divide-y divide-[#EAE8E2] border-y border-[#EAE8E2]">
        {[
          {
            id: "fabric",
            title: "Fabric & Care",
            content:
              product.fabric_and_care ||
              "Refer to internal garment care label.",
          },
          {
            id: "fit",
            title: "Fit & Sizing",
            content:
              product.fit_notes ||
              "Designed with a contemporary tailored proportion.",
          },
          {
            id: "shipping",
            title: "Shipping & Returns",
            content:
              "Standard shipping ₹99 across India; complimentary on orders above ₹2,999. Unworn garments with tags attached may be returned within 14 days of delivery.",
          },
        ].map((section) => {
          const isOpen = openAccordion === section.id;
          return (
            <div key={section.id}>
              <button
                type="button"
                onClick={() => setOpenAccordion(isOpen ? "" : section.id)}
                aria-expanded={isOpen}
                className="flex w-full items-center justify-between py-4 text-left text-xs font-medium uppercase tracking-[0.14em] text-[#111111]"
              >
                <span>{section.title}</span>
                <ChevronDown
                  className={`h-4 w-4 text-[#888780] transition-transform ${
                    isOpen ? "rotate-180" : ""
                  }`}
                />
              </button>
              {isOpen ? (
                <p className="pb-4 text-xs leading-relaxed text-[#252522]">
                  {section.content}
                </p>
              ) : null}
            </div>
          );
        })}
      </div>

      <FindYourFitDrawer
        open={fitDrawerOpen}
        onClose={() => setFitDrawerOpen(false)}
        productSlug={product.slug}
        productName={product.name}
        isComingSoon={isComingSoon}
        onSelectSize={(size) => {
          if (!isComingSoon) handleSizeSelect(size);
        }}
      />
    </div>
  );
}
