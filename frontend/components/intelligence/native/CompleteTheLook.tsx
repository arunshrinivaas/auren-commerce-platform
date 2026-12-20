"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import { commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";
import type { CommerceProductRec, VisualizerOut } from "@/types/commerce";

interface CompleteTheLookProps {
  anchorProductId: string;
  anchorProductName: string;
  anchorCategorySlug?: string;
  heading?: string;
  limit?: number;
}

export function CompleteTheLook({
  anchorProductId,
  anchorProductName,
  heading = "Complete the Look",
  limit = 3,
}: CompleteTheLookProps) {
  const [items, setItems] = useState<CommerceProductRec[]>([]);
  const [loading, setLoading] = useState(true);
  const [visualizing, setVisualizing] = useState(false);
  const [vizResult, setVizResult] = useState<VisualizerOut | null>(null);
  const [vizError, setVizError] = useState<string | null>(null);
  const [savedViz, setSavedViz] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const res = await commerceApi.completeLookIntelligence({
          anchor_product_id: anchorProductId,
          limit,
        });
        if (!cancelled) {
          setItems(res.items);
        }
      } catch {
        if (!cancelled) setItems([]);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [anchorProductId, limit]);

  async function handleVisualiseLook() {
    setVisualizing(true);
    setVizError(null);
    setSavedViz(false);
    try {
      const productIds = [anchorProductId, ...items.map((i) => i.product_id)].slice(
        0,
        4
      );
      const res = await commerceApi.visualizerGenerate({
        title: `${anchorProductName} Look`,
        product_ids: productIds,
        scene: "Warm Stone Studio",
        visual_style: "Editorial Minimal",
      });
      setVizResult(res);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      if (
        msg.toLowerCase().includes("401") ||
        msg.toLowerCase().includes("not authenticated") ||
        msg.toLowerCase().includes("unauthorized")
      ) {
        setVizError("Sign in to your AUREN account to visualise and save looks.");
      } else {
        setVizError(msg || "Unable to generate look preview right now.");
      }
    } finally {
      setVisualizing(false);
    }
  }

  async function handleSaveVisualization() {
    if (!vizResult) return;
    try {
      const updated = await commerceApi.saveVisualization(vizResult.id);
      setVizResult(updated);
      setSavedViz(true);
    } catch {
      setVizError("Unable to save visualisation.");
    }
  }

  if (loading || items.length === 0) return null;

  return (
    <section
      className="mt-14 border-t border-[#EAE8E2] pt-10"
      data-testid="complete-the-look-section"
    >
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Curated Pairing
          </p>
          <h2 className="mt-1 text-xl font-medium text-[#111111]">{heading}</h2>
        </div>

        <button
          type="button"
          onClick={handleVisualiseLook}
          disabled={visualizing}
          data-testid="visualise-this-look-button"
          className="border border-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-[#F7F6F3] disabled:opacity-50"
        >
          {visualizing ? "Composing Look…" : "Visualise this Look"}
        </button>
      </div>

      {vizError && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border border-[#792F36]/30 bg-[#792F36]/5 px-4 py-3 text-xs text-[#792F36]">
          <span>{vizError}</span>
          <Link href="/account" className="underline font-medium">
            Sign In
          </Link>
        </div>
      )}

      {vizResult && (
        <div
          className="mt-6 grid gap-6 border border-[#EAE8E2] bg-[#F7F6F3] p-5 sm:grid-cols-12"
          data-testid="pdp-visualizer-preview"
        >
          <div className="sm:col-span-5">
            {vizResult.generated_image_url ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={vizResult.generated_image_url}
                alt={vizResult.title}
                className="w-full aspect-[4/5] object-cover bg-[#EAE8E2]"
              />
            ) : (
              <div className="flex aspect-[4/5] items-center justify-center bg-[#EAE8E2] p-4 text-center text-xs text-[#5A5852]">
                Editorial composition prepared ({vizResult.resolved_items.length}{" "}
                pieces)
              </div>
            )}
          </div>
          <div className="flex flex-col justify-between gap-4 sm:col-span-7">
            <div>
              <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                {vizResult.scene} · {vizResult.visual_style}
              </p>
              <h3 className="mt-1 font-serif text-xl text-[#111111]">
                {vizResult.title}
              </h3>
              <p className="mt-2 text-xs leading-relaxed text-[#5A5852]">
                {vizResult.disclosure}
              </p>
              <ul className="mt-4 space-y-1.5 text-xs text-[#252522]">
                {vizResult.resolved_items.map((ri, idx) => (
                  <li key={idx}>
                    · {ri.name} ({ri.source})
                  </li>
                ))}
              </ul>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={handleSaveVisualization}
                disabled={savedViz || vizResult.is_saved}
                className="bg-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3] hover:bg-[#792F36] disabled:opacity-50"
              >
                {savedViz || vizResult.is_saved
                  ? "Saved to Account"
                  : "Save Look"}
              </button>
              <button
                type="button"
                onClick={() => setVizResult(null)}
                className="border border-[#252522]/25 px-4 py-2 text-[11px] uppercase tracking-[0.14em] text-[#252522]"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="mt-6 grid grid-cols-1 gap-6 sm:grid-cols-3">
        {items.map((item) => (
          <Link
            key={item.product_id}
            href={`/products/${item.slug}`}
            className="group block border border-[#EAE8E2] bg-white p-3 transition-colors hover:border-[#111111]"
          >
            <MediaFrame
              imagePath={getProductPrimaryImage(
                item.slug,
                item.primary_image_path ?? null
              )}
              alt={item.name}
              aspectClass="aspect-[3/4]"
            />
            <div className="mt-3 flex items-baseline justify-between gap-2">
              <p className="truncate text-xs font-medium text-[#111111] group-hover:text-[#792F36]">
                {item.name}
              </p>
              <p className="shrink-0 text-xs text-[#252522]">
                {formatINR(item.price_paise)}
              </p>
            </div>
            <p className="mt-0.5 text-[11px] text-[#888780]">
              {item.reason}
            </p>
          </Link>
        ))}
      </div>
    </section>
  );
}
