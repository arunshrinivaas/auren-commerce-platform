"use client";

import { Check, Shirt } from "lucide-react";
import Link from "next/link";
import React, { useState } from "react";

import { commerceApi } from "@/lib/api-client";

interface OrderItemWardrobeActionProps {
  orderNumber: string;
  orderItemId: string;
  fulfilmentStatus: string;
  eligibleForWardrobe: boolean;
  isSimulatedPayment?: boolean;
}

export function OrderItemWardrobeAction({
  orderNumber,
  orderItemId,
  fulfilmentStatus,
  eligibleForWardrobe,
  isSimulatedPayment = false,
}: OrderItemWardrobeActionProps) {
  const [statusVal, setStatusVal] = useState(fulfilmentStatus);
  const [eligibleVal, setEligibleVal] = useState(eligibleForWardrobe);
  const [busy, setBusy] = useState(false);
  const [added, setAdded] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleAdd() {
    setBusy(true);
    setError(null);
    try {
      await commerceApi.addVerifiedPurchaseToWardrobe(orderItemId);
      setAdded(true);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Sign in to confirm ownership in your Digital Wardrobe."
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleSimulateDelivered() {
    setBusy(true);
    setError(null);
    try {
      const updated = await commerceApi.transitionOrderFulfilment(orderNumber, {
        fulfilment_status: "DELIVERED",
        order_item_id: orderItemId,
      });
      const match = updated.items.find((i) => i.id === orderItemId);
      setStatusVal(match?.fulfilment_status || "DELIVERED");
      setEligibleVal(Boolean(match?.eligible_for_wardrobe ?? true));
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not update fulfilment status."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-3 pt-1" data-testid={`order-item-wardrobe-${orderItemId}`}>
      <span className="border border-[#252522]/20 bg-[#FAF8F4] px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
        Fulfilment: {statusVal}
      </span>

      {added ? (
        <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#2E6F40]">
          <Check className="h-3.5 w-3.5" />
          Added to Digital Wardrobe ·{" "}
          <Link href="/intelligence/wardrobe" className="underline">
            View Wardrobe
          </Link>
        </span>
      ) : eligibleVal ? (
        <button
          type="button"
          data-testid={`add-to-wardrobe-${orderItemId}`}
          disabled={busy}
          onClick={handleAdd}
          className="inline-flex items-center gap-1.5 border border-[#111111] bg-[#111111] px-3 py-1 text-[10px] uppercase tracking-[0.14em] text-white disabled:opacity-50"
        >
          <Shirt className="h-3 w-3" />
          <span>{busy ? "Confirming…" : "Add to Digital Wardrobe"}</span>
        </button>
      ) : (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] text-[#888780]">
            {["CANCELLED", "RETURNED", "REFUNDED"].includes(statusVal)
              ? `Ineligible (${statusVal.toLowerCase()})`
              : "Add to Wardrobe unlocks upon delivery"}
          </span>
          {isSimulatedPayment &&
          ["PROCESSING", "SHIPPED"].includes(statusVal) ? (
            <button
              type="button"
              data-testid={`simulate-deliver-${orderItemId}`}
              disabled={busy}
              onClick={handleSimulateDelivered}
              className="border border-[#252522]/30 bg-white px-2.5 py-0.5 text-[10px] uppercase tracking-[0.12em] text-[#111111] hover:border-[#111111]"
            >
              {busy ? "Updating…" : "Mark Delivered (Demo)"}
            </button>
          ) : null}
        </div>
      )}

      {error ? (
        <span className="text-[11px] text-[#792F36]" role="alert">
          {error}
        </span>
      ) : null}
    </div>
  );
}
