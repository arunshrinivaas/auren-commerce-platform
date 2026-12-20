"use client";

import React, { useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type { CartIntelligenceResponse } from "@/types/commerce";

export function CartIntelligencePanel({ itemCount }: { itemCount: number }) {
  const [insights, setInsights] = useState<CartIntelligenceResponse | null>(
    null
  );

  useEffect(() => {
    let cancelled = false;
    if (itemCount <= 0) return;
    commerceApi
      .getCartIntelligence()
      .then((res) => {
        if (!cancelled) setInsights(res);
      })
      .catch(() => {
        if (!cancelled) setInsights(null);
      });
    return () => {
      cancelled = true;
    };
  }, [itemCount]);

  if (!insights || insights.notices.length === 0) return null;

  return (
    <section
      className="mt-8 border border-[#EAE8E2] bg-[#F7F6F3] p-5 text-xs"
      data-testid="cart-intelligence-panel"
    >
      <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#888780]">
        Bag Guidance
      </p>
      <ul className="mt-3 space-y-2 text-[#252522]">
        {insights.notices.map((n, idx) => (
          <li key={idx} className="leading-relaxed">
            · {n.message}
          </li>
        ))}
      </ul>
    </section>
  );
}
