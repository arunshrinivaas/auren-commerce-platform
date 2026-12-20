import { cookies } from "next/headers";
import Link from "next/link";
import { notFound } from "next/navigation";
import React from "react";

import { OrderItemWardrobeAction } from "@/components/orders/OrderItemWardrobeAction";
import { formatINR, formatShortDate } from "@/lib/format";
import { BackendApiError, fetchOrderByNumber } from "@/lib/server-api";

export const dynamic = "force-dynamic";

interface OrderPageProps {
  params: Promise<{ orderNumber: string }>;
}

export default async function OrderConfirmationPage({
  params,
}: OrderPageProps) {
  const { orderNumber } = await params;
  const cookieStore = await cookies();
  const accessToken = cookieStore.get("auren_token")?.value;
  const receiptCookie = cookieStore.get("auren_order_receipt")?.value ?? "";
  const [cookieOrderNum, cookieToken] = receiptCookie.split(":", 2);
  const receiptToken =
    cookieOrderNum === orderNumber.trim().toUpperCase() && cookieToken
      ? cookieToken
      : undefined;

  let order;
  try {
    order = await fetchOrderByNumber(orderNumber, {
      accessToken,
      receiptToken,
    });
  } catch (err) {
    if (err instanceof BackendApiError && err.status === 404) {
      notFound();
    }
    throw err;
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-14 sm:px-8 sm:py-20">
      <div className="border-b border-[#EAE8E2] pb-8">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          Order Confirmation
        </p>
        <h1 className="mt-2 text-3xl font-medium text-[#111111]">
          {order.order_number}
        </h1>
        <p className="mt-2 text-xs text-[#888780]">
          Placed on {formatShortDate(order.created_at)} · Status: {order.status}
        </p>
      </div>

      <div className="mt-6 border border-[#792F36]/30 bg-[#EAE8E2]/50 p-4 text-xs text-[#252522]">
        <span className="font-semibold uppercase tracking-[0.14em] text-[#792F36]">
          {order.payment_status}
        </span>
        {" — "}
        {order.payment_notice}
      </div>

      <div className="mt-8 grid grid-cols-1 gap-8 border-b border-[#EAE8E2] pb-8 sm:grid-cols-2 text-xs">
        <div>
          <h2 className="font-semibold uppercase tracking-[0.14em] text-[#111111]">
            Shipping Destination
          </h2>
          <p className="mt-2 text-[#252522]">{order.shipping_address.recipient_name}</p>
          <p className="text-[#888780]">{order.shipping_address.line1}</p>
          {order.shipping_address.line2 ? (
            <p className="text-[#888780]">{order.shipping_address.line2}</p>
          ) : null}
          <p className="text-[#888780]">
            {order.shipping_address.city}, {order.shipping_address.state}{" "}
            {order.shipping_address.postal_code}
          </p>
        </div>

        <div>
          <h2 className="font-semibold uppercase tracking-[0.14em] text-[#111111]">
            Customer &amp; Delivery
          </h2>
          <p className="mt-2 text-[#252522]">{order.email}</p>
          <p className="mt-1 text-[#888780]">
            Method: {order.shipping_method} Delivery
          </p>
        </div>
      </div>

      <ul className="divide-y divide-[#EAE8E2] border-b border-[#EAE8E2]">
        {order.items.map((item) => {
          const modeLabel =
            item.fulfillment_mode === "ATELIER_BESPOKE"
              ? "Atelier Bespoke"
              : item.fulfillment_mode === "CUSTOMISED_ESSENTIAL"
                ? "Customised Essentials"
                : "Ready-to-Wear";
          const nextAction =
            item.fulfillment_mode === "READY_TO_WEAR"
              ? "Prepared for standard dispatch."
              : "Fabric reserved; queued for atelier craftsmanship.";

          return (
            <li key={item.id} className="space-y-3 py-5 text-xs">
              <div className="flex items-start justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-medium text-[#111111]">{item.product_name}</p>
                    <span className="border border-[#252522]/25 px-1.5 py-0.5 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
                      {modeLabel}
                    </span>
                  </div>
                  <p className="text-[#888780]">
                    {item.variant_label} · SKU {item.sku} · Qty {item.quantity}
                  </p>
                  {item.production_code && (
                    <p className="text-[#252522]">
                      Production Ref:{" "}
                      <span className="font-mono font-medium text-[#111111]">
                        {item.production_code}
                      </span>
                      {item.manufacturing_status
                        ? ` · Stage: ${item.manufacturing_status.replace(/_/g, " ")}`
                        : ""}
                    </p>
                  )}
                  <p className="text-[11px] text-[#888780]">Next: {nextAction}</p>
                  <OrderItemWardrobeAction
                    orderNumber={order.order_number}
                    orderItemId={item.id}
                    fulfilmentStatus={item.fulfilment_status || "PROCESSING"}
                    eligibleForWardrobe={Boolean(item.eligible_for_wardrobe)}
                    isSimulatedPayment={Boolean(order.is_simulated_payment)}
                  />
                </div>
                <p className="font-medium text-[#111111]">
                  {formatINR(item.line_total_paise)}
                </p>
              </div>

              {item.price_breakdown && (
                <div className="border border-[#EAE8E2] bg-[#EAE8E2]/30 p-3 text-[11px] text-[#252522] grid grid-cols-2 gap-x-6 gap-y-1 sm:grid-cols-4">
                  <span>
                    Base:{" "}
                    {formatINR(item.price_breakdown.base_product_price_paise ?? 0)}
                  </span>
                  <span>
                    Fabric:{" "}
                    {formatINR(item.price_breakdown.fabric_surcharge_paise ?? 0)}
                  </span>
                  <span>
                    Craft:{" "}
                    {formatINR(
                      item.price_breakdown.construction_and_finishing_paise ?? 0
                    )}
                  </span>
                  <span>
                    Personalisation:{" "}
                    {formatINR(item.price_breakdown.personalisation_paise ?? 0)}
                  </span>
                </div>
              )}
            </li>
          );
        })}
      </ul>

      <dl className="mt-6 space-y-2 text-xs">
        <div className="flex justify-between">
          <dt className="text-[#888780]">Subtotal</dt>
          <dd>{formatINR(order.subtotal_paise)}</dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-[#888780]">Shipping</dt>
          <dd>
            {order.shipping_paise === 0
              ? "Complimentary"
              : formatINR(order.shipping_paise)}
          </dd>
        </div>
        <div className="flex justify-between">
          <dt className="text-[#888780]">Estimated Tax</dt>
          <dd>{formatINR(order.tax_paise)}</dd>
        </div>
        <div className="flex justify-between border-t border-[#EAE8E2] pt-3 text-sm font-medium text-[#111111]">
          <dt>Total Paid</dt>
          <dd>{formatINR(order.total_paise)}</dd>
        </div>
      </dl>

      <div className="mt-10 flex flex-wrap gap-4">
        <Link
          href="/account/orders"
          className="inline-block border border-[#111111] bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] hover:bg-[#792F36]"
        >
          Care Instructions &amp; Reminders
        </Link>
        <Link
          href="/shop"
          className="inline-block border border-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#111111] hover:text-[#F7F6F3]"
        >
          Continue Browsing
        </Link>
      </div>
    </div>
  );
}
