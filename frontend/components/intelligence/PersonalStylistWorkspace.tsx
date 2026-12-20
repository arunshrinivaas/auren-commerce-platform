"use client";

import { Check, RefreshCw, Sparkles } from "lucide-react";
import Link from "next/link";
import React, { useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import type {
  Customer,
  StylistOutfit,
  StylistRecommendResponse,
  StylistSlotItem,
} from "@/types/commerce";

const SUGGESTED_PROMPTS = [
  "Suggest an outfit for a dinner date.",
  "I have a wedding reception this Saturday. Suggest three sophisticated outfits.",
  "Smart business meeting look using what I own.",
];

export function PersonalStylistWorkspace() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState<boolean>(false);
  const [prompt, setPrompt] = useState<string>("");
  const [occasion, setOccasion] = useState<string>("");
  const [budgetInr, setBudgetInr] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [currentResult, setCurrentResult] = useState<StylistRecommendResponse | null>(null);
  const [history, setHistory] = useState<StylistRecommendResponse[]>([]);
  const [savedIds, setSavedIds] = useState<Record<string, string>>({});

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const profile = await commerceApi.getMe();
        if (!active) return;
        setCustomer(profile);
        setAuthChecked(true);
        const hist = await commerceApi.getStylistHistory().catch(() => []);
        if (!active) return;
        setHistory(hist);
        if (hist.length > 0) setCurrentResult(hist[0]);
      } catch {
        if (!active) return;
        setCustomer(null);
        setAuthChecked(true);
      }
    }
    void init();
    return () => {
      active = false;
    };
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!prompt.trim()) return;
    setSubmitting(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await commerceApi.stylistRecommend({
        prompt: prompt.trim(),
        occasion: occasion.trim() || undefined,
        budget_max_inr: budgetInr ? Number(budgetInr) : undefined,
      });
      setCurrentResult(res);
      setHistory((prev) => [res, ...prev]);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not generate recommendations.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSaveOutfit(outfit: StylistOutfit) {
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const saved = await commerceApi.saveStylistOutfit(outfit.outfit_id);
      setSavedIds((prev) => ({ ...prev, [outfit.outfit_id]: saved.wardrobe_outfit_id }));
      setStatusMsg(`Saved "${saved.name}" to My Wardrobe.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not save outfit.");
    }
  }

  async function handleAlternatives(outfit: StylistOutfit) {
    setSubmitting(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await commerceApi.getStylistAlternatives(outfit.outfit_id);
      setCurrentResult(res);
      setHistory((prev) => [res, ...prev]);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not generate alternatives.");
    } finally {
      setSubmitting(false);
    }
  }

  if (authChecked && !customer) {
    return (
      <div className="auren-container auren-page-py">
        <div className="mx-auto max-w-xl border border-[#EAE8E2] bg-[#F7F6F3] p-8 text-center">
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
            AUREN Intelligence · Personal Stylist
          </p>
          <h1 className="mt-3 text-2xl font-medium text-[#111111]">
            Sign in for Personal Styling
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-[#252522]">
            Your Personal Stylist composes outfits from your private Digital Wardrobe and matches verified AUREN pieces where gaps exist.
          </p>
          <Link
            href="/account"
            className="mt-6 inline-block border border-[#111111] bg-[#111111] px-7 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3]"
          >
            Sign In / Create Account
          </Link>
        </div>
      </div>
    );
  }

  function renderSlot(slot: StylistSlotItem) {
    return (
      <div
        key={`${slot.slot}-${slot.name}`}
        className="flex items-center gap-3 border border-[#EAE8E2] bg-[#F7F6F3] p-2.5"
      >
        <div className="h-14 w-11 shrink-0 overflow-hidden bg-[#EAE8E2]/60">
          {slot.image_url ? (
            <img src={slot.image_url} alt={slot.name} className="h-full w-full object-cover" />
          ) : (
            <div className="flex h-full items-center justify-center text-[9px] uppercase text-[#888780]">
              {slot.status === "OWNED" ? "Owned" : "Gap"}
            </div>
          )}
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-2">
            <span className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
              {slot.slot}
            </span>
            <span
              className={`px-1.5 py-0.5 text-[9px] uppercase tracking-[0.12em] ${
                slot.status === "OWNED"
                  ? "border border-[#252522]/25 bg-[#EAE8E2] text-[#111111]"
                  : "border border-[#792F36]/30 text-[#792F36]"
              }`}
            >
              {slot.status === "OWNED" ? "Owned" : "Missing"}
            </span>
          </div>
          <p className="mt-0.5 truncate text-xs font-medium text-[#111111]">{slot.name}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="auren-container auren-page-py space-y-8">
      <div className="flex flex-col gap-4 border-b border-[#EAE8E2] pb-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
            AUREN Intelligence · Personal Stylist
          </p>
          <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
            Personal Stylist
          </h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[#252522]">
            Wardrobe-first outfit curation built around your Digital Wardrobe, occasion dress codes, and verified in-stock AUREN pieces.
          </p>
        </div>
        <Link
          href="/intelligence/wardrobe"
          className="inline-flex items-center gap-2 border border-[#252522]/30 px-4 py-2 text-xs uppercase tracking-[0.14em] text-[#111111] hover:border-[#111111]"
        >
          Open My Wardrobe
        </Link>
      </div>

      {/* Request Form */}
      <form
        onSubmit={handleSubmit}
        data-testid="stylist-request-form"
        className="border border-[#EAE8E2] bg-[#F7F6F3] p-5 space-y-4"
      >
        <div className="flex flex-wrap gap-2">
          {SUGGESTED_PROMPTS.map((sample) => (
            <button
              key={sample}
              type="button"
              onClick={() => setPrompt(sample)}
              className="border border-[#252522]/20 px-3 py-1 text-[11px] text-[#252522] hover:border-[#111111]"
            >
              {sample}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="md:col-span-6">
            <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
              Styling Request *
            </label>
            <input
              type="text"
              required
              data-testid="stylist-prompt-input"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Suggest an outfit for a dinner date."
              className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2.5 text-xs text-[#111111]"
            />
          </div>
          <div className="md:col-span-3">
            <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
              Occasion (Optional)
            </label>
            <input
              type="text"
              value={occasion}
              onChange={(e) => setOccasion(e.target.value)}
              placeholder="e.g. Dinner Date"
              className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2.5 text-xs text-[#111111]"
            />
          </div>
          <div className="md:col-span-3">
            <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
              Max Piece Budget (INR)
            </label>
            <input
              type="number"
              min={100}
              value={budgetInr}
              onChange={(e) => setBudgetInr(e.target.value)}
              placeholder="e.g. 8000"
              className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2.5 text-xs text-[#111111]"
            />
          </div>
        </div>

        <button
          type="submit"
          data-testid="stylist-submit-button"
          disabled={submitting}
          className="inline-flex items-center gap-2 border border-[#111111] bg-[#111111] px-6 py-2.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] disabled:opacity-50"
        >
          <Sparkles className="h-3.5 w-3.5" />
          {submitting ? "Composing Outfits..." : "Generate 3 Outfits"}
        </button>
      </form>

      {statusMsg ? (
        <div className="border border-[#252522]/25 bg-[#EAE8E2]/60 px-4 py-3 text-xs text-[#111111]">
          {statusMsg}
        </div>
      ) : null}
      {errorMsg ? (
        <div role="alert" className="border border-[#792F36]/30 bg-[#792F36]/10 px-4 py-3 text-xs text-[#792F36]">
          {errorMsg}
        </div>
      ) : null}

      {/* Three Outfit Combinations */}
      {currentResult ? (
        <section data-testid="stylist-results" className="space-y-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <h2 className="text-lg font-medium text-[#111111]">
                {currentResult.occasion} · {currentResult.formality_level}
              </h2>
              {currentResult.clarification_note ? (
                <p className="mt-1 text-xs text-[#888780]">{currentResult.clarification_note}</p>
              ) : null}
            </div>
            <span className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
              {currentResult.outfits.length} Combinations
            </span>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {currentResult.outfits.map((outfit) => {
              const isSaved = Boolean(outfit.saved_wardrobe_outfit_id || savedIds[outfit.outfit_id]);
              return (
                <article
                  key={outfit.outfit_id}
                  data-testid={`stylist-outfit-card-${outfit.outfit_id}`}
                  className="flex flex-col justify-between border border-[#EAE8E2] bg-[#F7F6F3] p-5 space-y-5"
                >
                  <div className="space-y-4">
                    <div className="flex items-start justify-between gap-2 border-b border-[#EAE8E2] pb-3">
                      <div>
                        <p className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                          {outfit.formality_level}
                        </p>
                        <h3 className="mt-1 text-base font-medium text-[#111111]">
                          {outfit.name}
                        </h3>
                      </div>
                      <span className="border border-[#252522]/20 px-2 py-0.5 text-[10px] uppercase tracking-[0.12em] text-[#111111]">
                        {Math.round(outfit.suitability_score * 100)}% Match
                      </span>
                    </div>

                    <div className="space-y-2">
                      {renderSlot(outfit.top)}
                      {renderSlot(outfit.bottom)}
                      {renderSlot(outfit.footwear)}
                      {outfit.outerwear ? renderSlot(outfit.outerwear) : null}
                    </div>

                    <div className="space-y-1.5 text-xs text-[#252522]">
                      <p>{outfit.styling_explanation}</p>
                      <p className="text-[11px] text-[#888780]">{outfit.colour_coordination}</p>
                    </div>

                    {outfit.recommended_products.length > 0 ? (
                      <div className="space-y-2 border-t border-[#EAE8E2] pt-3">
                        <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-[#888780]">
                          Complete the Outfit (In Stock)
                        </p>
                        {outfit.recommended_products.map((prod) => (
                          <Link
                            key={prod.product_id}
                            href={`/products/${prod.slug}`}
                            className="flex items-center justify-between gap-3 border border-[#EAE8E2] p-2 hover:border-[#111111]"
                          >
                            <div className="min-w-0">
                              <p className="truncate text-xs font-medium text-[#111111]">
                                {prod.name}
                              </p>
                              <p className="text-[10px] text-[#888780]">{prod.category_name}</p>
                            </div>
                            <span className="shrink-0 text-xs font-medium text-[#111111]">
                              {formatINR(prod.price_paise)}
                            </span>
                          </Link>
                        ))}
                      </div>
                    ) : null}
                  </div>

                  <div className="flex gap-2 border-t border-[#EAE8E2] pt-4">
                    <button
                      type="button"
                      data-testid="save-stylist-outfit-button"
                      disabled={isSaved}
                      onClick={() => handleSaveOutfit(outfit)}
                      className="inline-flex flex-1 items-center justify-center gap-1.5 border border-[#111111] bg-[#111111] py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3] disabled:opacity-50"
                    >
                      <Check className="h-3.5 w-3.5" />
                      {isSaved ? "Saved" : "Save Outfit"}
                    </button>
                    <button
                      type="button"
                      data-testid="alternatives-stylist-button"
                      disabled={submitting}
                      onClick={() => handleAlternatives(outfit)}
                      className="inline-flex items-center justify-center gap-1.5 border border-[#252522]/30 px-3 py-2 text-[11px] uppercase tracking-[0.14em] text-[#111111] hover:border-[#111111]"
                    >
                      <RefreshCw className="h-3.5 w-3.5" /> Alternatives
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </section>
      ) : null}

      {/* History */}
      {history.length > 1 ? (
        <section className="border-t border-[#EAE8E2] pt-6">
          <h2 className="text-xs font-medium uppercase tracking-[0.16em] text-[#888780]">
            Recent Styling Sessions
          </h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {history.slice(0, 6).map((h) => (
              <button
                key={h.recommendation_id}
                type="button"
                onClick={() => setCurrentResult(h)}
                className="border border-[#252522]/20 px-3 py-1.5 text-xs text-[#252522] hover:border-[#111111]"
              >
                {h.occasion} ({new Date(h.created_at).toLocaleDateString()})
              </button>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
