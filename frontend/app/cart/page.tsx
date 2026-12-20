"use client";

import { Minus, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import React from "react";

import { CartIntelligencePanel } from "@/components/commerce/CartIntelligencePanel";
import { CompleteTheLook } from "@/components/intelligence/native/CompleteTheLook";
import { EditorialSkeleton } from "@/components/shared/EditorialSkeleton";
import { MediaFrame } from "@/components/shared/MediaFrame";
import { useCart } from "@/hooks/useCart";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";

export default function CartPage() {
  const {
    cart,
    isLoading,
    isMutating,
    error,
    clearError,
    updateItem,
    removeItem,
  } = useCart();

  const items = cart?.items ?? [];
  const subtotal = cart?.subtotal_paise ?? 0;
  const shipping = cart?.shipping_paise ?? 0;
  const total = cart?.total_paise ?? 0;
  const threshold = cart?.free_shipping_threshold_paise ?? 299900;
  const remainingForFree = Math.max(0, threshold - subtotal);

  return (
    <div className="auren-container auren-page-py">
      <div className="border-b border-[#EAE8E2] pb-6">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          Order Preparation
        </p>
        <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
          Shopping Bag
        </h1>
      </div>

      {error ? (
        <div className="mt-6 flex items-center justify-between border border-[#792F36]/30 bg-[#792F36]/10 px-4 py-3 text-xs text-[#792F36]">
          <span>{error}</span>
          <button type="button" onClick={clearError} className="underline">
            Dismiss
          </button>
        </div>
      ) : null}

      {isLoading ? (
        <EditorialSkeleton variant="split" label="Loading shopping bag" />
      ) : items.length === 0 ? (
        <div className="py-20 text-center">
          <p className="text-base font-medium text-[#252522]">
            Your shopping bag is empty.
          </p>
          <p className="mt-2 text-xs text-[#888780]">
            Add garments from our collection to proceed to checkout.
          </p>
          <Link
            href="/shop"
            className="mt-6 inline-block border border-[#111111] bg-[#111111] px-6 py-3.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] hover:bg-[#252522]"
          >
            Continue Shopping
          </Link>
        </div>
      ) : (
        <div className="mt-10 grid grid-cols-1 gap-12 lg:grid-cols-12">
          <div className="lg:col-span-8">
            <ul className="divide-y divide-[#EAE8E2] border-b border-[#EAE8E2]">
              {items.map((item) => (
                <li key={item.id} className="flex gap-5 py-6">
                  <Link
                    href={`/products/${item.product_slug}`}
                    className="w-24 shrink-0 sm:w-28"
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
                    <div className="flex flex-col justify-between gap-2 sm:flex-row">
                      <div>
                        <Link
                          href={
                            item.configuration_id
                              ? `/form/${item.product_slug}`
                              : `/products/${item.product_slug}`
                          }
                          className="text-base font-medium text-[#111111] hover:underline"
                        >
                          {item.product_name}
                        </Link>
                        {item.configuration_id ? (
                          <div className="mt-1 space-y-1">
                            <span className="inline-block border border-[#252522]/20 px-1.5 py-0.5 text-[10px] uppercase tracking-[0.16em] text-[#252522]">
                              AUREN Form · Made to Order
                            </span>
                            <p className="text-xs text-[#888780]">
                              {item.configuration_summary || "Customised Essentials"} · {item.sku}
                            </p>
                          </div>
                        ) : (
                          <p className="mt-1 text-xs text-[#888780]">
                            {item.color_name} · Size {item.size} · {item.sku}
                          </p>
                        )}
                        <p className="mt-1 text-xs text-[#888780]">
                          Unit Price: {formatINR(item.unit_price_paise)}
                        </p>
                      </div>
                      <p className="text-base font-medium text-[#111111]">
                        {formatINR(item.line_total_paise)}
                      </p>
                    </div>

                    <div className="mt-4 flex items-center justify-between">
                      <div className="flex items-center border border-[#252522]/25">
                        <button
                          type="button"
                          disabled={isMutating}
                          onClick={() => updateItem(item.id, item.quantity - 1)}
                          aria-label={`Decrease quantity of ${item.product_name}`}
                          className="p-2 text-[#252522] hover:bg-[#EAE8E2] disabled:opacity-40"
                        >
                          <Minus className="h-3.5 w-3.5" />
                        </button>
                        <span className="px-4 text-xs font-medium text-[#111111]">
                          {item.quantity}
                        </span>
                        <button
                          type="button"
                          disabled={isMutating || item.quantity >= item.available_stock}
                          onClick={() => updateItem(item.id, item.quantity + 1)}
                          aria-label={`Increase quantity of ${item.product_name}`}
                          className="p-2 text-[#252522] hover:bg-[#EAE8E2] disabled:opacity-40"
                        >
                          <Plus className="h-3.5 w-3.5" />
                        </button>
                      </div>

                      <button
                        type="button"
                        disabled={isMutating}
                        onClick={() => removeItem(item.id)}
                        className="inline-flex items-center gap-1.5 text-xs text-[#888780] hover:text-[#792F36]"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        <span>Remove</span>
                      </button>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          </div>

          <aside className="lg:col-span-4">
            <div className="border border-[#EAE8E2] bg-[#EAE8E2]/30 p-6">
              <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                Order Summary
              </h2>

              <p className="mt-3 text-xs text-[#888780]">
                {remainingForFree === 0
                  ? "Your order qualifies for complimentary shipping."
                  : `Add ${formatINR(remainingForFree)} more for complimentary shipping above ₹2,999.`}
              </p>

              <dl className="mt-6 space-y-3 border-t border-[#EAE8E2] pt-4 text-xs">
                <div className="flex justify-between">
                  <dt className="text-[#888780]">Subtotal</dt>
                  <dd className="font-medium text-[#111111]">
                    {formatINR(subtotal)}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#888780]">Shipping</dt>
                  <dd className="font-medium text-[#111111]">
                    {shipping === 0 ? "Complimentary" : formatINR(shipping)}
                  </dd>
                </div>
                <div className="flex justify-between border-t border-[#EAE8E2] pt-3 text-sm font-medium text-[#111111]">
                  <dt>Total</dt>
                  <dd>{formatINR(total)}</dd>
                </div>
              </dl>

              <Link
                href="/checkout"
                className="mt-6 block w-full border border-[#111111] bg-[#111111] py-3.5 text-center text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
              >
                Proceed to Checkout
              </Link>
            </div>
          </aside>
        </div>
      )}

      {items.length > 0 ? (
        <>
          <CartIntelligencePanel itemCount={items.length} />
          <CompleteTheLook
            anchorProductId={items[0].product_id}
            anchorProductName={items[0].product_name}
            heading="Complete Your Bag"
          />
        </>
      ) : null}
    </div>
  );
}
