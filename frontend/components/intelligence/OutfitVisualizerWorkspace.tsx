"use client";

import { Check, RefreshCw, Sparkles, Trash2, X } from "lucide-react";
import Link from "next/link";
import React, { useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import { getProductPrimaryImage } from "@/lib/media-assets";
import type {
  Customer,
  ProductListItem,
  StylistRecommendResponse,
  VisualizerOut,
  WardrobeItem,
} from "@/types/commerce";

const SCENES = ["Warm Stone Studio", "Evening Architectural", "Tailored Daylight"];
const STYLES = ["Editorial Minimal", "Structured Tailoring", "Relaxed Contemporary"];

export function OutfitVisualizerWorkspace() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState<boolean>(false);
  const [catalogue, setCatalogue] = useState<ProductListItem[]>([]);
  const [wardrobe, setWardrobe] = useState<WardrobeItem[]>([]);
  const [stylistSessions, setStylistSessions] = useState<StylistRecommendResponse[]>([]);
  const [history, setHistory] = useState<VisualizerOut[]>([]);

  const [selectedProductIds, setSelectedProductIds] = useState<string[]>([]);
  const [selectedWardrobeIds, setSelectedWardrobeIds] = useState<string[]>([]);
  const [selectedStylistOutfitId, setSelectedStylistOutfitId] = useState<string | null>(null);
  const [title, setTitle] = useState<string>("Editorial Outfit Composition");
  const [scene, setScene] = useState<string>(SCENES[0]);
  const [visualStyle, setVisualStyle] = useState<string>(STYLES[0]);
  const [catFilter, setCatFilter] = useState<string>("ALL");
  const [sourceTab, setSourceTab] = useState<"catalogue" | "wardrobe" | "stylist">("catalogue");

  const [activeViz, setActiveViz] = useState<VisualizerOut | null>(null);
  const [generating, setGenerating] = useState<boolean>(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const profile = await commerceApi.getMe();
        if (!active) return;
        setCustomer(profile);
        setAuthChecked(true);
        const [prodRes, wdRes, stRes, vizRes] = await Promise.all([
          commerceApi.getProducts(new URLSearchParams({ page_size: "12" })).catch(() => null),
          commerceApi.getWardrobeItems().catch(() => null),
          commerceApi.getStylistHistory().catch(() => []),
          commerceApi.getVisualizerHistory().catch(() => []),
        ]);
        if (!active) return;
        if (prodRes) setCatalogue(prodRes.items);
        if (wdRes) setWardrobe(wdRes.items);
        setStylistSessions(stRes);
        setHistory(vizRes);
        if (vizRes.length > 0) setActiveViz(vizRes[0]);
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

  async function handleGenerate(regenerate = false) {
    if (selectedProductIds.length === 0 && selectedWardrobeIds.length === 0 && !selectedStylistOutfitId) {
      setErrorMsg("Select at least one AUREN product, wardrobe item, or stylist outfit.");
      return;
    }
    setGenerating(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const res = await commerceApi.visualizerGenerate({
        title,
        stylist_outfit_id: selectedStylistOutfitId,
        product_ids: selectedProductIds,
        wardrobe_item_ids: selectedWardrobeIds,
        scene,
        visual_style: visualStyle,
        idempotency_key: regenerate ? undefined : undefined,
      });
      setActiveViz(res);
      setHistory((prev) => [res, ...prev.filter((v) => v.id !== res.id)]);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not generate visualisation.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleSave(viz: VisualizerOut) {
    try {
      const saved = await commerceApi.saveVisualization(viz.id);
      setActiveViz(saved);
      setHistory((prev) => prev.map((v) => (v.id === saved.id ? saved : v)));
      setStatusMsg(`Saved "${saved.title}" to your visualisations.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not save visualisation.");
    }
  }

  async function handleDelete(vizId: string) {
    try {
      await commerceApi.deleteVisualization(vizId);
      setHistory((prev) => prev.filter((v) => v.id !== vizId));
      if (activeViz?.id === vizId) setActiveViz(null);
      setStatusMsg("Visualisation removed.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not delete visualisation.");
    }
  }

  if (authChecked && !customer) {
    return (
      <div className="auren-container auren-page-py">
        <div className="mx-auto max-w-xl border border-[#EAE8E2] bg-[#F7F6F3] p-8 text-center">
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
            AUREN Intelligence · Outfit Studio
          </p>
          <h1 className="mt-3 text-2xl font-medium text-[#111111]">
            Sign in to use the Outfit Visualizer
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-[#252522]">
            Compose complete looks from your Digital Wardrobe, Personal Stylist recommendations, and the AUREN catalogue.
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

  const categories = Array.from(new Set(catalogue.map((p) => p.category_name))).sort();
  const filteredCatalogue =
    catFilter === "ALL" ? catalogue : catalogue.filter((p) => p.category_name === catFilter);

  return (
    <div className="auren-container auren-page-py space-y-8">
      <div className="flex flex-col gap-4 border-b border-[#EAE8E2] pb-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
            AUREN Intelligence · Outfit Studio
          </p>
          <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
            AI Outfit Visualizer
          </h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[#252522]">
            Assemble complete outfits from AUREN pieces, your Digital Wardrobe, or Personal Stylist recommendations.
          </p>
        </div>
        <div className="flex gap-3">
          <Link
            href="/intelligence/stylist"
            className="border border-[#252522]/30 px-4 py-2 text-xs uppercase tracking-[0.14em] text-[#111111] hover:border-[#111111]"
          >
            Personal Stylist
          </Link>
          <Link
            href="/intelligence/wardrobe"
            className="border border-[#252522]/30 px-4 py-2 text-xs uppercase tracking-[0.14em] text-[#111111] hover:border-[#111111]"
          >
            My Wardrobe
          </Link>
        </div>
      </div>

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

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        {/* Left Panel: Selection & Composition */}
        <div className="lg:col-span-5 space-y-6 border border-[#EAE8E2] bg-[#F7F6F3] p-5">
          <div className="flex border-b border-[#EAE8E2] text-[11px] uppercase tracking-[0.14em]">
            {(
              [
                ["catalogue", "Catalogue"],
                ["wardrobe", "Wardrobe"],
                ["stylist", "Stylist Outfits"],
              ] as const
            ).map(([t, label]) => (
              <button
                key={t}
                type="button"
                onClick={() => setSourceTab(t)}
                className={`px-3.5 py-2 ${
                  sourceTab === t
                    ? "border-b-2 border-[#111111] font-medium text-[#111111]"
                    : "text-[#888780]"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {sourceTab === "catalogue" ? (
            <div className="space-y-3">
              <select
                value={catFilter}
                onChange={(e) => setCatFilter(e.target.value)}
                aria-label="Filter catalogue by category"
                className="w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs"
              >
                <option value="ALL">All Categories</option>
                {categories.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
              <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
                {filteredCatalogue.map((prod) => {
                  const selected = selectedProductIds.includes(prod.id);
                  const img = getProductPrimaryImage(prod.slug, prod.primary_image?.image_path);
                  return (
                    <button
                      key={prod.id}
                      type="button"
                      data-testid={`viz-select-product-${prod.slug}`}
                      onClick={() => {
                        setSelectedStylistOutfitId(null);
                        setSelectedProductIds((prev) =>
                          selected ? prev.filter((id) => id !== prod.id) : [...prev, prod.id]
                        );
                      }}
                      className={`flex w-full items-center gap-3 border p-2 text-left text-xs ${
                        selected ? "border-[#111111] bg-[#EAE8E2]/60" : "border-[#EAE8E2]"
                      }`}
                    >
                      <div className="h-12 w-9 shrink-0 bg-[#EAE8E2] overflow-hidden">
                        {img ? <img src={img} alt={prod.name} className="h-full w-full object-cover" /> : null}
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-[#111111]">{prod.name}</p>
                        <p className="text-[10px] text-[#888780]">{prod.category_name}</p>
                      </div>
                      <span className="text-[10px] uppercase tracking-[0.12em]">
                        {selected ? "Added" : "+ Add"}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          ) : sourceTab === "wardrobe" ? (
            <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
              {wardrobe.length === 0 ? (
                <p className="text-xs text-[#888780]">No items in My Wardrobe yet.</p>
              ) : (
                wardrobe.map((item) => {
                  const selected = selectedWardrobeIds.includes(item.id);
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => {
                        setSelectedStylistOutfitId(null);
                        setSelectedWardrobeIds((prev) =>
                          selected ? prev.filter((id) => id !== item.id) : [...prev, item.id]
                        );
                      }}
                      className={`flex w-full items-center justify-between gap-3 border p-2.5 text-left text-xs ${
                        selected ? "border-[#111111] bg-[#EAE8E2]/60" : "border-[#EAE8E2]"
                      }`}
                    >
                      <div>
                        <p className="font-medium text-[#111111]">{item.name}</p>
                        <p className="text-[10px] text-[#888780]">{item.category}</p>
                      </div>
                      <span className="text-[10px] uppercase tracking-[0.12em]">
                        {selected ? "Added" : "+ Add"}
                      </span>
                    </button>
                  );
                })
              )}
            </div>
          ) : (
            <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
              {stylistSessions.length === 0 ? (
                <p className="text-xs text-[#888780]">
                  No Personal Stylist outfits yet. Generate combinations in Personal Stylist first.
                </p>
              ) : (
                stylistSessions.flatMap((s) => s.outfits).map((o) => (
                  <button
                    key={o.outfit_id}
                    type="button"
                    data-testid={`viz-select-stylist-${o.outfit_id}`}
                    onClick={() => {
                      setSelectedStylistOutfitId(o.outfit_id);
                      setTitle(o.name);
                      const wIds: string[] = [];
                      for (const sl of [o.top, o.bottom, o.footwear, o.outerwear, ...o.accessories]) {
                        if (sl?.status === "OWNED" && sl.wardrobe_item_id) wIds.push(sl.wardrobe_item_id);
                      }
                      setSelectedWardrobeIds(wIds);
                      setSelectedProductIds(o.recommended_products.map((p) => p.product_id));
                    }}
                    className={`block w-full border p-2.5 text-left text-xs ${
                      selectedStylistOutfitId === o.outfit_id
                        ? "border-[#111111] bg-[#EAE8E2]/60"
                        : "border-[#EAE8E2]"
                    }`}
                  >
                    <p className="font-medium text-[#111111]">{o.name}</p>
                    <p className="text-[10px] text-[#888780]">{o.occasion_suitability}</p>
                  </button>
                ))
              )}
            </div>
          )}

          {/* Selected Garments + Controls */}
          <div className="space-y-3 border-t border-[#EAE8E2] pt-4 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                Selected Pieces ({selectedProductIds.length + selectedWardrobeIds.length})
              </span>
              {(selectedProductIds.length > 0 || selectedWardrobeIds.length > 0) ? (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedProductIds([]);
                    setSelectedWardrobeIds([]);
                    setSelectedStylistOutfitId(null);
                  }}
                  className="text-[10px] uppercase tracking-[0.12em] text-[#888780] hover:text-[#111111]"
                >
                  Clear All
                </button>
              ) : null}
            </div>

            <div className="flex flex-wrap gap-1.5">
              {selectedProductIds.map((pid) => {
                const p = catalogue.find((c) => c.id === pid);
                return (
                  <span
                    key={pid}
                    className="inline-flex items-center gap-1 border border-[#252522]/25 bg-[#EAE8E2]/50 px-2 py-1 text-[11px]"
                  >
                    {p?.name || pid}
                    <button
                      type="button"
                      aria-label={`Remove ${p?.name || pid}`}
                      onClick={() => setSelectedProductIds((prev) => prev.filter((id) => id !== pid))}
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                );
              })}
              {selectedWardrobeIds.map((wid) => {
                const w = wardrobe.find((c) => c.id === wid);
                return (
                  <span
                    key={wid}
                    className="inline-flex items-center gap-1 border border-[#252522]/25 bg-[#EAE8E2]/50 px-2 py-1 text-[11px]"
                  >
                    {w?.name || wid}
                    <button
                      type="button"
                      aria-label={`Remove ${w?.name || wid}`}
                      onClick={() => setSelectedWardrobeIds((prev) => prev.filter((id) => id !== wid))}
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                );
              })}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                  Scene
                </label>
                <select
                  value={scene}
                  onChange={(e) => setScene(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2 text-xs"
                >
                  {SCENES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                  Visual Style
                </label>
                <select
                  value={visualStyle}
                  onChange={(e) => setVisualStyle(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2 text-xs"
                >
                  {STYLES.map((st) => (
                    <option key={st} value={st}>{st}</option>
                  ))}
                </select>
              </div>
            </div>

            <button
              type="button"
              data-testid="viz-generate-button"
              disabled={generating}
              onClick={() => void handleGenerate(false)}
              className="inline-flex w-full items-center justify-center gap-2 border border-[#111111] bg-[#111111] py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {generating ? "Composing Visualisation..." : "Generate Outfit Visualisation"}
            </button>
          </div>
        </div>

        {/* Main Panel: Generated / Fallback Composition & History */}
        <div className="lg:col-span-7 space-y-6">
          {activeViz ? (
            <div
              data-testid="viz-preview-panel"
              className="border border-[#EAE8E2] bg-[#F7F6F3] p-6 space-y-5"
            >
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#EAE8E2] pb-4">
                <div>
                  <span
                    data-testid="viz-status-badge"
                    className="inline-block border border-[#252522]/25 bg-[#EAE8E2] px-2.5 py-0.5 text-[10px] uppercase tracking-[0.14em] text-[#111111]"
                  >
                    {activeViz.is_ai_generated
                      ? "AI Visualisation · Editorial Concept"
                      : "Editorial Outfit Composition (Fallback)"}
                  </span>
                  <h2 className="mt-2 text-xl font-medium text-[#111111]">
                    {activeViz.title}
                  </h2>
                  <p className="mt-0.5 text-xs text-[#888780]">
                    {activeViz.scene} · {activeViz.visual_style}
                  </p>
                </div>

                <div className="flex gap-2">
                  <button
                    type="button"
                    data-testid="viz-save-button"
                    disabled={activeViz.is_saved}
                    onClick={() => void handleSave(activeViz)}
                    className="inline-flex items-center gap-1.5 border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3] disabled:opacity-50"
                  >
                    <Check className="h-3.5 w-3.5" />
                    {activeViz.is_saved ? "Saved" : "Save Visualisation"}
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleGenerate(true)}
                    disabled={generating}
                    className="inline-flex items-center gap-1.5 border border-[#252522]/30 px-3 py-2 text-[11px] uppercase tracking-[0.14em] text-[#111111]"
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> Regenerate
                  </button>
                </div>
              </div>

              {activeViz.is_ai_generated && activeViz.generated_image_url ? (
                <div className="aspect-[3/4] max-h-[540px] w-full overflow-hidden border border-[#EAE8E2] bg-[#EAE8E2]">
                  <img
                    src={`/api/commerce${activeViz.generated_image_url.replace("/api/v1", "")}`}
                    alt={activeViz.title}
                    className="h-full w-full object-cover"
                  />
                </div>
              ) : (
                <div
                  data-testid="viz-fallback-board"
                  className="grid grid-cols-2 gap-4 bg-[#EAE8E2]/35 p-4 sm:grid-cols-3"
                >
                  {activeViz.resolved_items.map((it) => (
                    <div key={`${it.source}-${it.item_id}`} className="border border-[#EAE8E2] bg-[#F7F6F3] p-2">
                      <div className="aspect-[3/4] overflow-hidden bg-[#EAE8E2]/60">
                        {it.image_url ? (
                          <img src={it.image_url} alt={it.name} className="h-full w-full object-cover" />
                        ) : (
                          <div className="flex h-full items-center justify-center p-2 text-center text-[10px] uppercase text-[#888780]">
                            {it.category}
                          </div>
                        )}
                      </div>
                      <p className="mt-2 truncate text-xs font-medium text-[#111111]">{it.name}</p>
                      <p className="text-[10px] uppercase tracking-[0.12em] text-[#888780]">
                        {it.source}
                      </p>
                    </div>
                  ))}
                </div>
              )}

              <p
                data-testid="viz-disclosure"
                className="border-t border-[#EAE8E2] pt-3 text-[11px] leading-relaxed text-[#888780]"
              >
                {activeViz.disclosure}
              </p>
            </div>
          ) : (
            <div className="border border-[#EAE8E2] bg-[#EAE8E2]/25 p-12 text-center">
              <p className="text-base font-medium text-[#111111]">
                Compose Your Look
              </p>
              <p className="mx-auto mt-2 max-w-md text-xs leading-relaxed text-[#888780]">
                Select AUREN pieces, items from My Wardrobe, or a Personal Stylist outfit on the left to generate an editorial outfit composition.
              </p>
            </div>
          )}

          {/* History */}
          {history.length > 0 ? (
            <section data-testid="viz-history-list" className="space-y-3 border-t border-[#EAE8E2] pt-6">
              <h3 className="text-xs font-medium uppercase tracking-[0.16em] text-[#888780]">
                Visualisation History ({history.length})
              </h3>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {history.map((h) => (
                  <div
                    key={h.id}
                    data-testid={`viz-history-item-${h.id}`}
                    className="flex items-center justify-between gap-3 border border-[#EAE8E2] bg-[#F7F6F3] p-3"
                  >
                    <button
                      type="button"
                      onClick={() => setActiveViz(h)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <p className="truncate text-xs font-medium text-[#111111]">{h.title}</p>
                      <p className="text-[10px] text-[#888780]">
                        {h.resolved_items.length} items · {h.is_saved ? "Saved" : "Draft"}
                      </p>
                    </button>
                    <button
                      type="button"
                      data-testid={`viz-delete-${h.id}`}
                      aria-label={`Delete ${h.title}`}
                      onClick={() => void handleDelete(h.id)}
                      className="text-[#888780] hover:text-[#792F36]"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </section>
          ) : null}
        </div>
      </div>
    </div>
  );
}
