"use client";

import { Sparkles, ThumbsDown, ThumbsUp } from "lucide-react";
import Link from "next/link";
import React, { useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import type {
  OccasionOutfitResponse,
  UnifiedCustomerContext,
} from "@/types/commerce";

export function UnifiedCustomerIntelligencePanel() {
  const [context, setContext] = useState<UnifiedCustomerContext | null>(null);
  const [occasion, setOccasion] = useState<string>("Business Presentation");
  const [budgetInr, setBudgetInr] = useState<string>("");
  const [outfit, setOutfit] = useState<OccasionOutfitResponse | null>(null);
  const [busy, setBusy] = useState<boolean>(false);
  const [feedbackMsg, setFeedbackMsg] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    commerceApi
      .getUnifiedCustomerContext()
      .then((res) => {
        if (active) setContext(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  async function handleGenerateOccasion(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setFeedbackMsg(null);
    try {
      const budgetPaise = budgetInr.trim()
        ? Math.max(0, Math.round(Number(budgetInr) * 100))
        : null;
      const res = await commerceApi.generateOccasionOutfit({
        occasion,
        budget_max_paise: budgetPaise,
        prefer_owned_wardrobe: true,
      });
      setOutfit(res);
    } finally {
      setBusy(false);
    }
  }

  async function handleFeedback(
    feedbackType: "USEFUL" | "NOT_USEFUL" | "FIT_CORRECT" | "FIT_INCORRECT"
  ) {
    setFeedbackMsg(null);
    const res = await commerceApi.recordIntelligenceFeedback({
      feedback_type: feedbackType,
      note: occasion,
    });
    setContext(res.context);
    setFeedbackMsg(res.message);
  }

  if (!context) return null;

  return (
    <section
      data-testid="unified-intelligence-panel"
      className="mt-10 border border-[#252522]/15 bg-white p-6 space-y-6"
    >
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#252522]/10 pb-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#5C5952]">
            AUREN 18.3 · Unified Customer Intelligence
          </p>
          <h2 className="mt-1 font-serif text-2xl text-[#111111]">
            Context, Wardrobe Gaps & Occasion Optimisation
          </h2>
        </div>
        <div className="flex flex-wrap gap-2 text-[10px] uppercase tracking-[0.14em]">
          <span className="border border-[#252522]/20 px-2.5 py-1 text-[#252522]">
            Wardrobe: {context.wardrobe.total_items} items
          </span>
          <span className="border border-[#252522]/20 px-2.5 py-1 text-[#252522]">
            Orders: {context.purchases.total_orders}
          </span>
          <span className="border border-[#252522]/20 px-2.5 py-1 text-[#252522]">
            Derived Signals: {context.derived_signals.length}
          </span>
        </div>
      </div>

      {/* Confirmed vs Derived Summary */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3 text-xs">
        <div className="border border-[#252522]/10 bg-[#FAF8F4] p-4 space-y-1.5">
          <p className="font-medium uppercase tracking-[0.14em] text-[#111111]">
            Confirmed Profile
          </p>
          <p className="text-[#5C5952]">
            Excluded colours:{" "}
            {context.confirmed_profile.excluded_colors.length > 0
              ? context.confirmed_profile.excluded_colors.join(", ")
              : "None"}
          </p>
          <p className="text-[#5C5952]">
            Preferred styles:{" "}
            {context.confirmed_profile.preferred_styles.length > 0
              ? context.confirmed_profile.preferred_styles.join(", ")
              : "Not specified"}
          </p>
        </div>

        <div className="border border-[#252522]/10 bg-[#FAF8F4] p-4 space-y-1.5">
          <p className="font-medium uppercase tracking-[0.14em] text-[#111111]">
            Wardrobe Gaps
          </p>
          <p className="text-[#5C5952]">
            {context.wardrobe.wardrobe_gaps.length > 0
              ? context.wardrobe.wardrobe_gaps.join(", ")
              : "Core categories covered"}
          </p>
        </div>

        <div className="border border-[#252522]/10 bg-[#FAF8F4] p-4 space-y-1.5">
          <p className="font-medium uppercase tracking-[0.14em] text-[#111111]">
            Consent & Derived Learning
          </p>
          <p className="text-[#5C5952]">
            Personalisation:{" "}
            {context.consents.personalisation ? "Active" : "Revoked"} · Feedback events:{" "}
            {context.feedback.total_events}
          </p>
        </div>
      </div>

      {/* Occasion Outfit Optimisation */}
      <form onSubmit={handleGenerateOccasion} className="flex flex-wrap items-end gap-3 border-t border-[#252522]/10 pt-4">
        <label className="flex-1 min-w-[200px] text-xs text-[#252522]">
          <span className="block text-[10px] uppercase tracking-[0.14em] text-[#5C5952]">
            Occasion / Context
          </span>
          <input
            type="text"
            data-testid="unified-occasion-input"
            value={occasion}
            onChange={(e) => setOccasion(e.target.value)}
            className="mt-1 w-full border border-[#252522]/25 px-3 py-2 text-xs text-[#111111]"
            required
          />
        </label>
        <label className="w-40 text-xs text-[#252522]">
          <span className="block text-[10px] uppercase tracking-[0.14em] text-[#5C5952]">
            Max Budget (₹)
          </span>
          <input
            type="number"
            data-testid="unified-budget-input"
            value={budgetInr}
            onChange={(e) => setBudgetInr(e.target.value)}
            placeholder="Optional"
            className="mt-1 w-full border border-[#252522]/25 px-3 py-2 text-xs text-[#111111]"
          />
        </label>
        <button
          type="submit"
          data-testid="unified-occasion-submit"
          disabled={busy}
          className="inline-flex items-center gap-1.5 border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.14em] text-white disabled:opacity-50"
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span>{busy ? "Optimising…" : "Optimise Occasion Outfit"}</span>
        </button>
      </form>

      {outfit ? (
        <div
          data-testid="unified-occasion-result"
          className="border border-[#252522]/15 bg-[#FAF8F4] p-4 space-y-3"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs font-medium text-[#111111]">{outfit.explanation}</p>
            <span className="text-[10px] uppercase tracking-[0.14em] text-[#5C5952]">
              {outfit.execution_mode} · {outfit.latency_ms} ms
            </span>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {outfit.slots.map((s) => (
              <div
                key={`${s.slot}-${s.item_id}`}
                className="border border-[#252522]/15 bg-white p-3 text-xs space-y-1"
              >
                <p className="text-[10px] uppercase tracking-[0.14em] text-[#5C5952]">
                  {s.slot} · {s.already_owned ? "Owned Wardrobe" : "Catalogue"}
                </p>
                <p className="font-medium text-[#111111]">{s.name}</p>
                {s.price_paise != null ? (
                  <p className="text-[11px] text-[#252522]">{formatINR(s.price_paise)}</p>
                ) : null}
                <p className="text-[11px] text-[#5C5952]">{s.rationale}</p>
                {s.slug ? (
                  <Link
                    href={`/products/${s.slug}`}
                    className="inline-block text-[10px] uppercase tracking-[0.12em] underline text-[#111111]"
                  >
                    View Product
                  </Link>
                ) : null}
              </div>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2 border-t border-[#252522]/10 pt-3">
            <span className="text-[11px] text-[#5C5952]">Was this recommendation helpful?</span>
            <button
              type="button"
              data-testid="unified-feedback-useful"
              onClick={() => handleFeedback("USEFUL")}
              className="inline-flex items-center gap-1 border border-[#252522]/25 bg-white px-2.5 py-1 text-[10px] uppercase text-[#111111]"
            >
              <ThumbsUp className="h-3 w-3" />
              <span>Useful</span>
            </button>
            <button
              type="button"
              data-testid="unified-feedback-not-useful"
              onClick={() => handleFeedback("NOT_USEFUL")}
              className="inline-flex items-center gap-1 border border-[#252522]/25 bg-white px-2.5 py-1 text-[10px] uppercase text-[#792F36]"
            >
              <ThumbsDown className="h-3 w-3" />
              <span>Not Useful</span>
            </button>
          </div>
        </div>
      ) : null}

      {feedbackMsg ? (
        <p data-testid="unified-feedback-status" className="text-xs text-[#2E6F40]">
          {feedbackMsg}
        </p>
      ) : null}
    </section>
  );
}
