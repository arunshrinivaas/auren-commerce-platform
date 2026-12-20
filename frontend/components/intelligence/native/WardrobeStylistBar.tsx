"use client";

import React, { useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type { StylistOutfit, VisualizerOut } from "@/types/commerce";

export function WardrobeStylistBar() {
  const [occasion, setOccasion] = useState("Smart Casual");
  const [loading, setLoading] = useState(false);
  const [outfits, setOutfits] = useState<StylistOutfit[]>([]);
  const [viz, setViz] = useState<VisualizerOut | null>(null);
  const [visualizingId, setVisualizingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleStyleWardrobe() {
    setLoading(true);
    setError(null);
    setViz(null);
    try {
      const res = await commerceApi.stylistRecommend({
        prompt: `Style an outfit from my wardrobe for ${occasion}`,
        occasion,
      });
      setOutfits(res.outfits);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to style wardrobe right now."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleVisualiseCombo(outfit: StylistOutfit) {
    setVisualizingId(outfit.outfit_id);
    setError(null);
    try {
      const res = await commerceApi.visualizerGenerate({
        title: outfit.name,
        stylist_outfit_id: outfit.outfit_id,
        scene: "Warm Stone Studio",
        visual_style: "Editorial Minimal",
      });
      setViz(res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to visualise combination."
      );
    } finally {
      setVisualizingId(null);
    }
  }

  return (
    <section
      className="mx-auto max-w-[1440px] px-4 pt-8 sm:px-6 lg:px-10"
      data-testid="wardrobe-stylist-bar"
    >
      <div className="border border-[#EAE8E2] bg-[#F7F6F3] p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.16em] text-[#888780]">
              Wardrobe Styling
            </p>
            <h2 className="mt-1 font-serif text-xl text-[#111111]">
              Style My Wardrobe
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              value={occasion}
              onChange={(e) => setOccasion(e.target.value)}
              aria-label="Select styling occasion"
              className="border border-[#252522]/25 bg-white px-3 py-2 text-xs text-[#111111]"
            >
              <option value="Smart Casual">Smart Casual</option>
              <option value="Evening Dinner">Evening Dinner</option>
              <option value="Business Travel">Business Travel</option>
              <option value="Weekend Minimal">Weekend Minimal</option>
            </select>
            <button
              type="button"
              onClick={handleStyleWardrobe}
              disabled={loading}
              data-testid="style-my-wardrobe-btn"
              className="bg-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3] hover:bg-[#792F36] disabled:opacity-50"
            >
              {loading ? "Styling…" : "Style my Wardrobe"}
            </button>
          </div>
        </div>

        {error && (
          <p className="mt-3 text-xs text-[#792F36]" role="alert">
            {error}
          </p>
        )}

        {outfits.length > 0 && (
          <div
            className="mt-5 grid gap-4 sm:grid-cols-3"
            data-testid="wardrobe-stylist-outfits"
          >
            {outfits.map((o) => (
              <div
                key={o.outfit_id}
                className="flex flex-col justify-between border border-[#EAE8E2] bg-white p-4 text-xs"
              >
                <div>
                  <p className="font-serif text-base text-[#111111]">{o.name}</p>
                  <p className="mt-1 text-[#5A5852] leading-relaxed">
                    {o.styling_explanation}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleVisualiseCombo(o)}
                  disabled={visualizingId === o.outfit_id}
                  className="mt-4 border border-[#111111] px-3 py-1.5 text-[10px] font-medium uppercase tracking-[0.14em] text-[#111111] hover:bg-[#111111] hover:text-[#F7F6F3] disabled:opacity-50"
                >
                  {visualizingId === o.outfit_id
                    ? "Visualising…"
                    : "Visualise this Combination"}
                </button>
              </div>
            ))}
          </div>
        )}

        {viz && (
          <div
            className="mt-5 flex flex-wrap items-center gap-4 border border-[#EAE8E2] bg-white p-4 text-xs"
            data-testid="wardrobe-viz-result"
          >
            {viz.generated_image_url && (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={viz.generated_image_url}
                alt={viz.title}
                className="h-28 w-22 object-cover bg-[#EAE8E2]"
              />
            )}
            <div className="min-w-0 flex-1">
              <p className="font-serif text-base text-[#111111]">{viz.title}</p>
              <p className="mt-1 text-[#5A5852]">{viz.disclosure}</p>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
