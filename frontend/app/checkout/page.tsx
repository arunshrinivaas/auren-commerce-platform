"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useEffect, useRef, useState } from "react";

import { EditorialSkeleton } from "@/components/shared/EditorialSkeleton";
import { useCart } from "@/hooks/useCart";
import { ApiClientError, commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";

export default function CheckoutPage() {
  const router = useRouter();
  const { cart, refreshCart, isLoading: cartLoading } = useCart();

  const [email, setEmail] = useState("");
  const [recipientName, setRecipientName] = useState("");
  const [line1, setLine1] = useState("");
  const [line2, setLine2] = useState("");
  const [city, setCity] = useState("");
  const [stateName, setStateName] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [phone, setPhone] = useState("");
  const [shippingMethod, setShippingMethod] = useState<"Standard" | "Express">(
    "Standard"
  );
  const [submitting, setSubmitting] = useState(false);
  const submittingRef = useRef(false);
  const [error, setError] = useState<string | null>(null);
  const [repriceRequired, setRepriceRequired] = useState(false);
  const [confirmReprice, setConfirmReprice] = useState(false);

  // Pre-fill from authenticated account if signed in.
  useEffect(() => {
    commerceApi
      .getMe()
      .then((customer) => {
        setEmail((prev) => prev || customer.email);
        const def =
          customer.addresses.find((a) => a.is_default) || customer.addresses[0];
        if (def) {
          setRecipientName((prev) => prev || def.recipient_name);
          setLine1((prev) => prev || def.line1);
          setLine2((prev) => prev || def.line2 || "");
          setCity((prev) => prev || def.city);
          setStateName((prev) => prev || def.state);
          setPostalCode((prev) => prev || def.postal_code);
          setPhone((prev) => prev || def.phone || "");
        } else {
          setRecipientName(
            (prev) => prev || `${customer.first_name} ${customer.last_name}`
          );
        }
      })
      .catch(() => {
        // Guest checkout is supported; ignore 401.
      });
  }, []);

  const items = cart?.items ?? [];

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (submittingRef.current || submitting) return;
    if (repriceRequired && !confirmReprice) {
      setError("Please confirm the updated server-calculated prices before placing your order.");
      return;
    }
    submittingRef.current = true;
    setError(null);
    setSubmitting(true);
    try {
      const order = await commerceApi.checkout({
        email,
        shipping_method: shippingMethod,
        simulate_payment: true,
        confirm_reprice: confirmReprice,
        shipping_address: {
          recipient_name: recipientName,
          line1,
          line2: line2 || undefined,
          city,
          state: stateName,
          postal_code: postalCode,
          country: "IN",
          phone: phone || undefined,
        },
      });
      await refreshCart();
      if (order.receipt_token) {
        await fetch("/api/orders/receipt-session", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            order_number: order.order_number,
            receipt_token: order.receipt_token,
          }),
        });
      }
      router.push(`/orders/${order.order_number}`);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 409) {
        if (err.message.toUpperCase().includes("PRICE_CHANGED")) {
          setRepriceRequired(true);
          setConfirmReprice(false);
          await refreshCart();
          setError(
            "Pricing for a configured item has changed since it was added to your bag. Review the updated Bag Summary and confirm below to proceed."
          );
        } else {
          await refreshCart();
          setError(err.message);
        }
      } else {
        setError(
          err instanceof Error ? err.message : "Unable to complete checkout."
        );
      }
    } finally {
      submittingRef.current = false;
      setSubmitting(false);
    }
  }

  return (
    <div className="auren-container auren-page-py">
      <div className="border-b border-[#EAE8E2] pb-6">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          Order Completion
        </p>
        <h1 className="mt-2 auren-h1 font-medium text-[#111111]">Checkout</h1>
      </div>

      {cartLoading ? (
        <EditorialSkeleton variant="split" label="Loading checkout" />
      ) : items.length === 0 ? (
        <div className="py-20 text-center">
          <p className="text-sm text-[#252522]">
            Your shopping bag is empty. Add items before checking out.
          </p>
          <Link
            href="/shop"
            className="mt-5 inline-block border border-[#111111] bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3]"
          >
            Return to Shop
          </Link>
        </div>
      ) : (
        <div className="mt-10 grid grid-cols-1 gap-12 lg:grid-cols-12">
          <form onSubmit={handleSubmit} className="space-y-8 lg:col-span-7">
            {/* Simulated Payment Notice */}
            <div className="border border-[#792F36]/30 bg-[#EAE8E2]/50 p-4 text-xs leading-relaxed text-[#252522]">
              <p className="font-semibold uppercase tracking-[0.14em] text-[#792F36]">
                Payment Preview Notice
              </p>
              <p className="mt-1">
                Order payment is recorded in preview mode. No real card or
                payment gateway is charged, and all totals and inventory checks
                are validated by the AUREN backend.
              </p>
            </div>

            {error ? (
              <div
                role="alert"
                className="border border-[#792F36] bg-[#792F36]/10 p-4 text-xs text-[#792F36]"
              >
                {error}
              </div>
            ) : null}

            <div className="space-y-4">
              <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                1. Contact Information
              </h2>
              <div>
                <label
                  htmlFor="checkout-email"
                  className="block text-xs text-[#888780]"
                >
                  Email Address *
                </label>
                <input
                  id="checkout-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                />
              </div>
            </div>

            <div className="space-y-4 border-t border-[#EAE8E2] pt-6">
              <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                2. Shipping Address (India)
              </h2>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label
                    htmlFor="recipient-name"
                    className="block text-xs text-[#888780]"
                  >
                    Full Name *
                  </label>
                  <input
                    id="recipient-name"
                    type="text"
                    required
                    value={recipientName}
                    onChange={(e) => setRecipientName(e.target.value)}
                    className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label htmlFor="line1" className="block text-xs text-[#888780]">
                    Address Line 1 *
                  </label>
                  <input
                    id="line1"
                    type="text"
                    required
                    value={line1}
                    onChange={(e) => setLine1(e.target.value)}
                    className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label htmlFor="line2" className="block text-xs text-[#888780]">
                    Address Line 2 (Optional)
                  </label>
                  <input
                    id="line2"
                    type="text"
                    value={line2}
                    onChange={(e) => setLine2(e.target.value)}
                    className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                  />
                </div>

                <div>
                  <label htmlFor="city" className="block text-xs text-[#888780]">
                    City *
                  </label>
                  <input
                    id="city"
                    type="text"
                    required
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                  />
                </div>

                <div>
                  <label htmlFor="state" className="block text-xs text-[#888780]">
                    State *
                  </label>
                  <input
                    id="state"
                    type="text"
                    required
                    value={stateName}
                    onChange={(e) => setStateName(e.target.value)}
                    className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                  />
                </div>

                <div>
                  <label
                    htmlFor="postal-code"
                    className="block text-xs text-[#888780]"
                  >
                    PIN Code *
                  </label>
                  <input
                    id="postal-code"
                    type="text"
                    required
                    value={postalCode}
                    onChange={(e) => setPostalCode(e.target.value)}
                    className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                  />
                </div>

                <div>
                  <label htmlFor="phone" className="block text-xs text-[#888780]">
                    Phone (Optional)
                  </label>
                  <input
                    id="phone"
                    type="tel"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                  />
                </div>
              </div>
            </div>

            <div className="space-y-3 border-t border-[#EAE8E2] pt-6">
              <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                3. Delivery Method
              </h2>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {(["Standard", "Express"] as const).map((method) => (
                  <button
                    key={method}
                    type="button"
                    onClick={() => setShippingMethod(method)}
                    className={`border p-4 text-left text-xs transition-colors ${
                      shippingMethod === method
                        ? "border-[#111111] bg-[#EAE8E2]/50"
                        : "border-[#252522]/20 hover:border-[#252522]"
                    }`}
                  >
                    <p className="font-medium uppercase tracking-[0.12em] text-[#111111]">
                      {method} Delivery
                    </p>
                    <p className="mt-1 text-[#888780]">
                      ₹99 standard · Free above ₹2,999
                    </p>
                  </button>
                ))}
              </div>
            </div>

            {repriceRequired && (
              <div className="border border-[#111111] bg-[#EAE8E2]/60 p-4 text-xs space-y-3">
                <p className="font-semibold uppercase tracking-[0.14em] text-[#111111]">
                  Explicit Price Confirmation Required
                </p>
                <label className="flex items-start gap-2 text-[#111111]">
                  <input
                    type="checkbox"
                    checked={confirmReprice}
                    onChange={(e) => setConfirmReprice(e.target.checked)}
                    className="mt-0.5 h-4 w-4 accent-[#111111]"
                  />
                  <span>
                    I have reviewed the updated server-calculated unit prices and total in
                    the Bag Summary and confirm proceeding with checkout.
                  </span>
                </label>
              </div>
            )}

            <button
              type="submit"
              disabled={submitting || (repriceRequired && !confirmReprice)}
              className="w-full border border-[#111111] bg-[#111111] py-4 text-xs font-medium uppercase tracking-[0.18em] text-[#F7F6F3] transition-colors hover:bg-[#252522] disabled:opacity-50"
            >
              {submitting ? "Confirming Order..." : "Complete Order"}
            </button>
          </form>

          {/* Authoritative Bag Summary */}
          <aside className="lg:col-span-5">
            <div className="border border-[#EAE8E2] bg-[#EAE8E2]/30 p-6">
              <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                Bag Summary ({cart?.item_count ?? 0})
              </h2>

              <ul className="mt-5 divide-y divide-[#EAE8E2]">
                {items.map((item) => (
                  <li
                    key={item.id}
                    className="flex items-start justify-between gap-4 py-3 text-xs"
                  >
                    <div>
                      <p className="font-medium text-[#111111]">
                        {item.product_name}
                      </p>
                      {item.configuration_id ? (
                        <div className="mt-0.5 space-y-0.5">
                          <span className="inline-block border border-[#252522]/25 px-1.5 py-0.5 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
                            {item.fulfillment_mode === "ATELIER_BESPOKE"
                              ? "Atelier Bespoke"
                              : "AUREN Form"}
                          </span>
                          <p className="text-[#888780]">
                            {item.configuration_summary || "Customised Configuration"} ×{" "}
                            {item.quantity}
                          </p>
                        </div>
                      ) : (
                        <p className="mt-0.5 text-[#888780]">
                          {item.color_name} · {item.size} × {item.quantity}
                        </p>
                      )}
                    </div>
                    <p className="font-medium text-[#252522]">
                      {formatINR(item.line_total_paise)}
                    </p>
                  </li>
                ))}
              </ul>

              <dl className="mt-5 space-y-2.5 border-t border-[#EAE8E2] pt-4 text-xs">
                <div className="flex justify-between">
                  <dt className="text-[#888780]">Subtotal</dt>
                  <dd className="text-[#111111]">
                    {formatINR(cart?.subtotal_paise ?? 0)}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#888780]">Shipping</dt>
                  <dd className="text-[#111111]">
                    {(cart?.shipping_paise ?? 0) === 0
                      ? "Complimentary"
                      : formatINR(cart?.shipping_paise ?? 0)}
                  </dd>
                </div>
                <div className="flex justify-between border-t border-[#EAE8E2] pt-3 text-sm font-medium text-[#111111]">
                  <dt>Total (INR)</dt>
                  <dd>{formatINR(cart?.total_paise ?? 0)}</dd>
                </div>
              </dl>
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
