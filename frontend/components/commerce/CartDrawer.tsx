"use client";

import { Minus, Plus, Trash2, X } from "lucide-react";
import Link from "next/link";
import React from "react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import { useCart } from "@/hooks/useCart";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";

export function CartDrawer() {
  const {
    cart,
    isDrawerOpen,
    closeDrawer,
    isMutating,
    error,
    clearError,
    updateItem,
    removeItem,
  } = useCart();

  if (!isDrawerOpen) return null;

  const items = cart?.items ?? [];
  const subtotal = cart?.subtotal_paise ?? 0;
  const shipping = cart?.shipping_paise ?? 0;
  const threshold = cart?.free_shipping_threshold_paise ?? 299900;
  const remainingForFree = Math.max(0, threshold - subtotal);

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-[#111111]/40"
      role="dialog"
      aria-modal="true"
      aria-label="Shopping bag"
    >
      <div className="flex h-full w-full max-w-md flex-col bg-[#F7F6F3] border-l border-[#EAE8E2]">
        <div className="flex items-center justify-between border-b border-[#EAE8E2] px-6 py-4">
          <h2 className="text-xs font-semibold uppercase tracking-[0.18em] text-[#111111]">
            Shopping Bag ({cart?.item_count ?? 0})
          </h2>
          <button
            type="button"
            onClick={closeDrawer}
            aria-label="Close shopping bag"
            className="p-1 text-[#252522] hover:text-[#111111]"
          >
            <X className="h-5 w-5 stroke-[1.5]" />
          </button>
        </div>

        {error ? (
          <div className="flex items-center justify-between border-b border-[#792F36]/30 bg-[#792F36]/10 px-6 py-2.5 text-xs text-[#792F36]">
            <span>{error}</span>
            <button type="button" onClick={clearError} className="underline ml-2">
              Dismiss
            </button>
          </div>
        ) : null}

        <div className="flex-1 overflow-y-auto px-6 py-5">
          {items.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center py-12">
              <p className="text-sm font-medium text-[#252522]">
                Your shopping bag is currently empty.
              </p>
              <p className="mt-2 text-xs text-[#888780] max-w-xs">
                Explore our current season silhouettes in Shirts, Outerwear, and Tailored Trousers.
              </p>
              <Link
                href="/shop"
                onClick={closeDrawer}
                className="mt-6 border border-[#111111] bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
              >
                Explore Shop All
              </Link>
            </div>
          ) : (
            <ul className="divide-y divide-[#EAE8E2]">
              {items.map((item) => (
                <li key={item.id} className="flex gap-4 py-5">
                  <Link
                    href={`/products/${item.product_slug}`}
                    onClick={closeDrawer}
                    className="w-20 shrink-0"
                  >
                    <MediaFrame
                      imagePath={getProductPrimaryImage(
                        item.product_slug,
                        item.image_path,
                        item.color_name
                      )}
                      alt={`${item.product_name} — ${item.color_name}`}
                      label={item.color_name}
                      sublabel={item.size}
                      aspectClass="aspect-[3/4]"
                    />
                  </Link>
                  <div className="flex flex-1 flex-col justify-between">
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <Link
                          href={
                            item.configuration_id
                              ? `/form/${item.product_slug}`
                              : `/products/${item.product_slug}`
                          }
                          onClick={closeDrawer}
                          className="text-sm font-medium text-[#111111] hover:underline"
                        >
                          {item.product_name}
                        </Link>
                        <p className="text-sm font-medium text-[#252522]">
                          {formatINR(item.line_total_paise)}
                        </p>
                      </div>
                      {item.configuration_id ? (
                        <div className="mt-1 space-y-0.5">
                          <span className="inline-block border border-[#252522]/20 px-1.5 py-0.5 text-[10px] uppercase tracking-[0.16em] text-[#252522]">
                            AUREN Form
                          </span>
                          <p className="text-xs text-[#888780]">
                            {item.configuration_summary || "Customised Essentials"}
                          </p>
                        </div>
                      ) : (
                        <p className="mt-1 text-xs text-[#888780]">
                          {item.color_name} · Size {item.size}
                        </p>
                      )}
                    </div>

                    <div className="mt-3 flex items-center justify-between">
                      <div className="flex items-center border border-[#252522]/25">
                        <button
                          type="button"
                          disabled={isMutating}
                          onClick={() => updateItem(item.id, item.quantity - 1)}
                          aria-label={`Decrease quantity of ${item.product_name}`}
                          className="p-1.5 text-[#252522] hover:bg-[#EAE8E2] disabled:opacity-40"
                        >
                          <Minus className="h-3 w-3" />
                        </button>
                        <span className="px-3 text-xs font-medium text-[#111111]">
                          {item.quantity}
                        </span>
                        <button
                          type="button"
                          disabled={isMutating || item.quantity >= item.available_stock}
                          onClick={() => updateItem(item.id, item.quantity + 1)}
                          aria-label={`Increase quantity of ${item.product_name}`}
                          className="p-1.5 text-[#252522] hover:bg-[#EAE8E2] disabled:opacity-40"
                        >
                          <Plus className="h-3 w-3" />
                        </button>
                      </div>

                      <button
                        type="button"
                        disabled={isMutating}
                        onClick={() => removeItem(item.id)}
                        aria-label={`Remove ${item.product_name}`}
                        className="text-[#888780] hover:text-[#792F36] disabled:opacity-40"
                      >
                        <Trash2 className="h-4 w-4 stroke-[1.5]" />
                      </button>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        {items.length > 0 ? (
          <div className="border-t border-[#EAE8E2] bg-[#F7F6F3] px-6 py-5">
            <p className="mb-3 text-[11px] text-[#888780]">
              {remainingForFree === 0
                ? "Complimentary shipping unlocked."
                : `Add ${formatINR(remainingForFree)} more for complimentary shipping (standard ₹99).`}
            </p>
            <div className="flex items-center justify-between text-xs text-[#252522]">
              <span>Subtotal</span>
              <span className="font-semibold text-[#111111]">
                {formatINR(subtotal)}
              </span>
            </div>
            <div className="mt-1.5 flex items-center justify-between text-xs text-[#888780]">
              <span>Estimated Shipping</span>
              <span>{shipping === 0 ? "Complimentary" : formatINR(shipping)}</span>
            </div>
            <div className="mt-5 grid grid-cols-2 gap-3">
              <Link
                href="/cart"
                onClick={closeDrawer}
                className="border border-[#252522] py-3 text-center text-xs font-medium uppercase tracking-[0.14em] text-[#111111] transition-colors hover:bg-[#EAE8E2]"
              >
                View Bag
              </Link>
              <Link
                href="/checkout"
                onClick={closeDrawer}
                className="border border-[#111111] bg-[#111111] py-3 text-center text-xs font-medium uppercase tracking-[0.14em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
              >
                Checkout
              </Link>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
