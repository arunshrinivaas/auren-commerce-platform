"use client";

import {
  Camera,
  Check,
  Heart,
  Layers,
  Plus,
  Search,
  ShoppingBag,
  Sparkles,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import Link from "next/link";
import React, { useCallback, useEffect, useMemo, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type {
  Customer,
  Order,
  WardrobeCompleteness,
  WardrobeItem,
  WardrobeOutfit,
} from "@/types/commerce";

const RAIL_SECTIONS = ["Shirts", "T-shirts", "Trousers", "Denim", "Outerwear", "Knitwear"] as const;
const SHELF_SECTIONS = ["Footwear"] as const;
const COMPARTMENT_SECTIONS = ["Accessories", "Jewellery", "Bags"] as const;
const GROOMING_SECTIONS = ["Grooming"] as const;
const ALL_SECTIONS = [
  ...RAIL_SECTIONS,
  ...SHELF_SECTIONS,
  ...COMPARTMENT_SECTIONS,
  ...GROOMING_SECTIONS,
];

function resolveItemImageSrc(item: WardrobeItem): string | null {
  if (item.images.length > 0) {
    return `/api/commerce${item.images[0].url.replace("/api/v1", "")}`;
  }
  if (item.product_image_path) {
    return item.product_image_path;
  }
  return null;
}

export function WardrobeWalkInCloset() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState<boolean>(false);
  const [items, setItems] = useState<WardrobeItem[]>([]);
  const [completeness, setCompleteness] = useState<WardrobeCompleteness | null>(null);
  const [hasConsent, setHasConsent] = useState<boolean>(false);
  const [outfits, setOutfits] = useState<WardrobeOutfit[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Filters & view state
  const [activeView, setActiveView] = useState<"closet" | "outfits">("closet");
  const [activeSection, setActiveSection] = useState<string>("ALL");
  const [colorFilter, setColorFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [favouritesOnly, setFavouritesOnly] = useState<boolean>(false);

  // Detail drawer & onboarding modal
  const [selectedItem, setSelectedItem] = useState<WardrobeItem | null>(null);
  const [onboardingOpen, setOnboardingOpen] = useState<boolean>(false);
  const [onboardingTab, setOnboardingTab] = useState<"upload" | "manual" | "purchase">("upload");
  const [consentCheckbox, setConsentCheckbox] = useState<boolean>(false);
  const [uploadHint, setUploadHint] = useState<string>("");
  const [uploading, setUploading] = useState<boolean>(false);

  // Confirm / edit classification state
  const [pendingConfirmItem, setPendingConfirmItem] = useState<WardrobeItem | null>(null);
  const [confCategory, setConfCategory] = useState<string>("Shirts");
  const [confType, setConfType] = useState<string>("");
  const [confName, setConfName] = useState<string>("");
  const [confColors, setConfColors] = useState<string>("");
  const [confPattern, setConfPattern] = useState<string>("Solid");
  const [confSilhouette, setConfSilhouette] = useState<string>("Regular");
  const [confStyle, setConfStyle] = useState<string>("Minimal");
  const [confMaterial, setConfMaterial] = useState<string>("");
  const [confMaterialVerified, setConfMaterialVerified] = useState<boolean>(false);
  const [confNotes, setConfNotes] = useState<string>("");

  // Outfit creation state
  const [outfitModalOpen, setOutfitModalOpen] = useState<boolean>(false);
  const [outfitName, setOutfitName] = useState<string>("");
  const [outfitOccasion, setOutfitOccasion] = useState<string>("Everyday");
  const [outfitNotes, setOutfitNotes] = useState<string>("");
  const [outfitItemIds, setOutfitItemIds] = useState<string[]>([]);

  const loadWardrobe = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const profile = await commerceApi.getMe();
      setCustomer(profile);
      setAuthChecked(true);
      const [wardrobeRes, outfitsRes, ordersRes] = await Promise.all([
        commerceApi.getWardrobeItems({
          category: activeSection === "ALL" ? undefined : activeSection,
          color: colorFilter || undefined,
          q: searchQuery || undefined,
          favourites_only: favouritesOnly,
        }),
        commerceApi.getWardrobeOutfits().catch(() => [] as WardrobeOutfit[]),
        commerceApi.getMyOrders().catch(() => [] as Order[]),
      ]);
      setItems(wardrobeRes.items);
      setCompleteness(wardrobeRes.completeness);
      setHasConsent(wardrobeRes.wardrobe_storage_consent);
      setOutfits(outfitsRes);
      setOrders(ordersRes);
    } catch {
      setCustomer(null);
      setAuthChecked(true);
    } finally {
      setLoading(false);
    }
  }, [activeSection, colorFilter, favouritesOnly, searchQuery]);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const profile = await commerceApi.getMe();
        if (!active) return;
        setCustomer(profile);
        setAuthChecked(true);
        const [wardrobeRes, outfitsRes, ordersRes] = await Promise.all([
          commerceApi.getWardrobeItems({
            category: activeSection === "ALL" ? undefined : activeSection,
            color: colorFilter || undefined,
            q: searchQuery || undefined,
            favourites_only: favouritesOnly,
          }),
          commerceApi.getWardrobeOutfits().catch(() => [] as WardrobeOutfit[]),
          commerceApi.getMyOrders().catch(() => [] as Order[]),
        ]);
        if (!active) return;
        setItems(wardrobeRes.items);
        setCompleteness(wardrobeRes.completeness);
        setHasConsent(wardrobeRes.wardrobe_storage_consent);
        setOutfits(outfitsRes);
        setOrders(ordersRes);
      } catch {
        if (!active) return;
        setCustomer(null);
        setAuthChecked(true);
      } finally {
        if (active) setLoading(false);
      }
    }
    void init();
    return () => {
      active = false;
    };
  }, [activeSection, colorFilter, favouritesOnly, searchQuery]);

  function openConfirmDialog(item: WardrobeItem) {
    setPendingConfirmItem(item);
    setConfCategory(item.category);
    setConfType(item.garment_type);
    setConfName(item.name);
    setConfColors(item.attributes.dominant_colors.join(", "));
    setConfPattern(item.attributes.pattern);
    setConfSilhouette(item.attributes.silhouette);
    setConfStyle(item.attributes.style);
    setConfMaterial(item.attributes.material || "");
    setConfMaterialVerified(item.attributes.material_confirmed);
    setConfNotes(item.notes);
  }

  async function handleFileUpload(file: File | null) {
    if (!file) return;
    setErrorMsg(null);
    setStatusMsg(null);
    setUploading(true);
    try {
      if (!hasConsent) {
        if (!consentCheckbox) {
          throw new Error("Please grant private wardrobe storage consent before uploading.");
        }
        await commerceApi.grantWardrobeConsent(true);
        setHasConsent(true);
      }
      const created = await commerceApi.uploadWardrobeItem(file, uploadHint);
      setOnboardingOpen(false);
      setUploadHint("");
      if (created.duplicate_warning) {
        setStatusMsg("Notice: a similar photograph already exists in your wardrobe.");
      }
      openConfirmDialog(created);
      await loadWardrobe();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleConfirmSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!pendingConfirmItem) return;
    setErrorMsg(null);
    try {
      const updated = await commerceApi.confirmWardrobeItem(pendingConfirmItem.id, {
        category: confCategory,
        garment_type: confType,
        name: confName,
        dominant_colors: confColors
          .split(",")
          .map((c) => c.trim())
          .filter(Boolean),
        pattern: confPattern,
        silhouette: confSilhouette,
        style: confStyle,
        material: confMaterial || null,
        material_confirmed: Boolean(confMaterial && confMaterialVerified),
        notes: confNotes,
      });
      setPendingConfirmItem(null);
      setSelectedItem(updated);
      setStatusMsg(`${updated.name} confirmed and saved to your wardrobe.`);
      await loadWardrobe();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not confirm item.");
    }
  }

  async function handleManualCreate(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    try {
      const created = await commerceApi.createManualWardrobeItem({
        category: confCategory,
        garment_type: confType || confCategory,
        name: confName,
        dominant_colors: confColors
          .split(",")
          .map((c) => c.trim())
          .filter(Boolean),
        pattern: confPattern,
        silhouette: confSilhouette,
        style: confStyle,
        material: confMaterial || null,
        material_confirmed: Boolean(confMaterial && confMaterialVerified),
        notes: confNotes,
      });
      setOnboardingOpen(false);
      setSelectedItem(created);
      setStatusMsg(`${created.name} added to your wardrobe.`);
      await loadWardrobe();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not add item.");
    }
  }

  async function handleToggleFavourite(item: WardrobeItem) {
    try {
      const updated = await commerceApi.updateWardrobeItem(item.id, {
        is_favourite: !item.is_favourite,
      });
      setItems((prev) => prev.map((it) => (it.id === item.id ? updated : it)));
      if (selectedItem?.id === item.id) setSelectedItem(updated);
    } catch {
      // ignore transient error
    }
  }

  async function handleDeleteItem(item: WardrobeItem) {
    try {
      await commerceApi.deleteWardrobeItem(item.id);
      if (selectedItem?.id === item.id) setSelectedItem(null);
      setStatusMsg(`${item.name} removed from your wardrobe.`);
      await loadWardrobe();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not delete item.");
    }
  }

  const availableColors = useMemo(() => {
    const set = new Set<string>();
    items.forEach((it) =>
      it.attributes.dominant_colors.forEach((c) => set.add(c))
    );
    return Array.from(set).sort();
  }, [items]);

  const paidOrders = useMemo(
    () =>
      orders.filter(
        (o) => o.payment_status === "PAID" || o.payment_status === "SIMULATED_PAID"
      ),
    [orders]
  );

  if (authChecked && !customer) {
    return (
      <div className="auren-container auren-page-py">
        <div className="mx-auto max-w-xl border border-[#EAE8E2] bg-[#F7F6F3] p-8 text-center">
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
            AUREN Intelligence · Private Walk-In Closet
          </p>
          <h1 className="mt-3 text-2xl font-medium text-[#111111]">
            Sign in to access My Wardrobe
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-[#252522]">
            Your garment photographs, wardrobe sections, and outfit combinations are stored privately under your AUREN account.
          </p>
          <Link
            href="/account"
            className="mt-6 inline-block border border-[#111111] bg-[#111111] px-7 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] hover:bg-[#252522]"
          >
            Sign In / Create Account
          </Link>
        </div>
      </div>
    );
  }

  function renderGarmentCard(item: WardrobeItem) {
    const imgSrc = resolveItemImageSrc(item);
    return (
      <article
        key={item.id}
        data-testid={`wardrobe-card-${item.id}`}
        className="group relative flex flex-col border border-[#EAE8E2] bg-[#F7F6F3] transition-colors hover:border-[#252522]/40"
      >
        <button
          type="button"
          onClick={() => setSelectedItem(item)}
          className="block text-left focus:outline-none"
        >
          <div className="relative aspect-[3/4] w-full overflow-hidden bg-[#EAE8E2]/60">
            {imgSrc ? (
              <img
                src={imgSrc}
                alt={item.name}
                className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.02]"
              />
            ) : (
              <div className="flex h-full flex-col items-center justify-center p-4 text-center">
                <span className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                  {item.category}
                </span>
                <span className="mt-1 text-xs font-medium text-[#111111]">
                  {item.garment_type}
                </span>
              </div>
            )}
            {item.processing_status !== "CONFIRMED" ? (
              <span className="absolute top-2 left-2 border border-[#792F36]/40 bg-[#F7F6F3]/95 px-2 py-0.5 text-[9px] uppercase tracking-[0.14em] text-[#792F36]">
                Confirm Details
              </span>
            ) : null}
          </div>
          <div className="p-3">
            <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
              {item.source_type === "AUREN_PURCHASED" ? "AUREN Piece" : "Personal"}
            </p>
            <h3 className="mt-0.5 line-clamp-1 text-xs font-medium text-[#111111]">
              {item.name}
            </h3>
            <p className="mt-1 text-[11px] text-[#888780]">
              {item.attributes.dominant_colors.join(" · ") || item.garment_type}
            </p>
          </div>
        </button>
        <button
          type="button"
          aria-label={`Favourite ${item.name}`}
          onClick={() => handleToggleFavourite(item)}
          className="absolute top-2 right-2 flex h-7 w-7 items-center justify-center border border-[#252522]/15 bg-[#F7F6F3]/90 text-[#252522] hover:border-[#111111]"
        >
          <Heart
            className={`h-3.5 w-3.5 ${item.is_favourite ? "fill-[#792F36] text-[#792F36]" : ""}`}
          />
        </button>
      </article>
    );
  }

  function renderZone(
    title: string,
    subtitle: string,
    sections: readonly string[],
    zoneStyle: "rail" | "shelf" | "compartment" | "grooming"
  ) {
    const zoneItems = items.filter((it) => sections.includes(it.category));
    if (activeSection !== "ALL" && !sections.includes(activeSection)) return null;
    if (zoneItems.length === 0 && activeSection === "ALL") return null;

    return (
      <section
        key={title}
        data-testid={`wardrobe-zone-${zoneStyle}`}
        className="space-y-4 border-t border-[#EAE8E2] pt-8"
      >
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h2 className="text-lg font-medium text-[#111111]">{title}</h2>
            <p className="text-xs text-[#888780]">{subtitle}</p>
          </div>
          <span className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
            {zoneItems.length} {zoneItems.length === 1 ? "piece" : "pieces"}
          </span>
        </div>

        {zoneStyle === "rail" ? (
          <div className="space-y-3">
            <div className="h-[2px] w-full bg-gradient-to-r from-[#252522]/25 via-[#252522]/60 to-[#252522]/25" />
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
              {zoneItems.map(renderGarmentCard)}
            </div>
          </div>
        ) : zoneStyle === "shelf" ? (
          <div className="border-b-4 border-[#EAE8E2] pb-5">
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
              {zoneItems.map(renderGarmentCard)}
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-4 bg-[#EAE8E2]/25 p-4 sm:grid-cols-3 lg:grid-cols-5">
            {zoneItems.map(renderGarmentCard)}
          </div>
        )}
      </section>
    );
  }

  return (
    <div className="auren-container auren-page-py space-y-8">
      {/* Header */}
      <div className="flex flex-col gap-5 border-b border-[#EAE8E2] pb-6 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
            AUREN Intelligence · Private Walk-In Closet
          </p>
          <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
            My Wardrobe
          </h1>
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[#252522]">
            Organise your personal garments and verified AUREN pieces across hanging rails, footwear shelves, compartments, and outfit collections.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            data-testid="add-garment-button"
            onClick={() => {
              setConfCategory("Shirts");
              setConfType("");
              setConfName("");
              setConfColors("");
              setConfMaterial("");
              setConfNotes("");
              setOnboardingOpen(true);
            }}
            className="inline-flex items-center gap-2 border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-[#F7F6F3] hover:bg-[#252522]"
          >
            <Plus className="h-3.5 w-3.5" /> Add Garment
          </button>
          <button
            type="button"
            data-testid="create-outfit-button"
            onClick={() => setOutfitModalOpen(true)}
            disabled={items.length === 0}
            className="inline-flex items-center gap-2 border border-[#252522]/30 px-5 py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-[#111111] hover:border-[#111111] disabled:opacity-40"
          >
            <Layers className="h-3.5 w-3.5" /> Create Outfit
          </button>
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

      {/* Completeness Bar & View Tabs */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="flex border-b border-[#EAE8E2]">
          <button
            type="button"
            onClick={() => setActiveView("closet")}
            className={`px-5 py-2.5 text-xs font-medium uppercase tracking-[0.14em] ${
              activeView === "closet"
                ? "border-b-2 border-[#111111] text-[#111111]"
                : "text-[#888780]"
            }`}
          >
            Walk-In Closet ({completeness?.total_items ?? items.length})
          </button>
          <button
            type="button"
            data-testid="wardrobe-outfits-tab"
            onClick={() => setActiveView("outfits")}
            className={`px-5 py-2.5 text-xs font-medium uppercase tracking-[0.14em] ${
              activeView === "outfits"
                ? "border-b-2 border-[#111111] text-[#111111]"
                : "text-[#888780]"
            }`}
          >
            Saved Outfits ({outfits.length})
          </button>
        </div>

        {completeness ? (
          <div className="flex flex-wrap items-center gap-4 text-xs text-[#888780]">
            <span>
              Confirmed: <strong className="text-[#111111]">{completeness.confirmed_items}</strong> / {completeness.total_items}
            </span>
            {completeness.missing_core_sections.length > 0 ? (
              <span>
                Open sections: {completeness.missing_core_sections.join(", ")}
              </span>
            ) : null}
          </div>
        ) : null}
      </div>

      {activeView === "closet" ? (
        <>
          {/* Filter & Section Bar */}
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => setActiveSection("ALL")}
                className={`border px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] ${
                  activeSection === "ALL"
                    ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                    : "border-[#252522]/20 text-[#252522]"
                }`}
              >
                All Sections
              </button>
              {ALL_SECTIONS.map((sec) => (
                <button
                  key={sec}
                  type="button"
                  onClick={() => setActiveSection(sec)}
                  className={`border px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] ${
                    activeSection === sec
                      ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                      : "border-[#252522]/20 text-[#252522]"
                  }`}
                >
                  {sec} ({completeness?.section_counts[sec] ?? 0})
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <div className="relative flex-1 min-w-[200px] max-w-sm">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-[#888780]" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search garments, silhouettes, or notes..."
                  className="w-full border border-[#252522]/25 bg-[#F7F6F3] py-2 pl-9 pr-3 text-xs text-[#111111]"
                />
              </div>
              <select
                value={colorFilter}
                onChange={(e) => setColorFilter(e.target.value)}
                aria-label="Filter by colour"
                className="border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs text-[#111111]"
              >
                <option value="">All Colours</option>
                {availableColors.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => setFavouritesOnly((v) => !v)}
                className={`inline-flex items-center gap-1.5 border px-3 py-2 text-xs ${
                  favouritesOnly
                    ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                    : "border-[#252522]/25 text-[#252522]"
                }`}
              >
                <Heart className="h-3.5 w-3.5" /> Favourites
              </button>
            </div>
          </div>

          {loading ? (
            <p className="py-10 text-xs text-[#888780]">Opening your wardrobe...</p>
          ) : items.length === 0 ? (
            <div
              data-testid="wardrobe-empty-state"
              className="border border-[#EAE8E2] bg-[#EAE8E2]/30 p-10 text-center"
            >
              <p className="text-base font-medium text-[#111111]">
                Your walk-in closet is ready
              </p>
              <p className="mx-auto mt-2 max-w-md text-xs leading-relaxed text-[#888780]">
                Upload a garment photograph, capture one with your camera, enter pieces manually, or import verified AUREN purchases.
              </p>
            </div>
          ) : (
            <div className="space-y-8">
              {renderZone(
                "Hanging Rails — Apparel",
                "Shirts, T-shirts, trousers, denim, outerwear, and knitwear",
                RAIL_SECTIONS,
                "rail"
              )}
              {renderZone(
                "Footwear Shelves",
                "Sneakers, loafers, derbies, boots, and sandals",
                SHELF_SECTIONS,
                "shelf"
              )}
              {renderZone(
                "Accessories, Jewellery & Carry Compartments",
                "Leather goods, eyewear, silver jewellery, and bags",
                COMPARTMENT_SECTIONS,
                "compartment"
              )}
              {renderZone(
                "Grooming Cabinet",
                "Skincare, fragrance, hair styling, and daily tools",
                GROOMING_SECTIONS,
                "grooming"
              )}
            </div>
          )}
        </>
      ) : (
        <div className="space-y-6" data-testid="wardrobe-outfits-list">
          {outfits.length === 0 ? (
            <div className="border border-[#EAE8E2] bg-[#EAE8E2]/30 p-10 text-center text-xs text-[#888780]">
              No saved outfits yet. Select garments from your closet to compose your first outfit.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
              {outfits.map((outfit) => (
                <article
                  key={outfit.id}
                  data-testid={`outfit-card-${outfit.id}`}
                  className="border border-[#EAE8E2] bg-[#F7F6F3] p-5 space-y-4"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                        {outfit.occasion}
                      </p>
                      <h3 className="mt-1 text-base font-medium text-[#111111]">
                        {outfit.name}
                      </h3>
                    </div>
                    <button
                      type="button"
                      aria-label={`Delete outfit ${outfit.name}`}
                      onClick={async () => {
                        await commerceApi.deleteWardrobeOutfit(outfit.id);
                        await loadWardrobe();
                      }}
                      className="text-[#888780] hover:text-[#792F36]"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                  {outfit.notes ? (
                    <p className="text-xs text-[#252522]">{outfit.notes}</p>
                  ) : null}
                  <div className="grid grid-cols-3 gap-2">
                    {outfit.items.map((it) => {
                      const src = resolveItemImageSrc(it);
                      return (
                        <div key={it.id} className="border border-[#EAE8E2] p-1.5 text-center">
                          <div className="aspect-[3/4] bg-[#EAE8E2]/60 overflow-hidden">
                            {src ? (
                              <img src={src} alt={it.name} className="h-full w-full object-cover" />
                            ) : null}
                          </div>
                          <p className="mt-1 truncate text-[10px] text-[#252522]">{it.name}</p>
                        </div>
                      );
                    })}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Garment Detail Drawer */}
      {selectedItem ? (
        <aside
          data-testid="wardrobe-detail-drawer"
          className="fixed inset-y-0 right-0 z-50 w-full max-w-md overflow-y-auto border-l border-[#EAE8E2] bg-[#F7F6F3] p-6 shadow-xl"
        >
          <div className="flex items-center justify-between border-b border-[#EAE8E2] pb-4">
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              {selectedItem.category}
            </p>
            <button
              type="button"
              onClick={() => setSelectedItem(null)}
              aria-label="Close detail drawer"
              className="text-[#252522] hover:text-[#111111]"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <div className="mt-5 space-y-5">
            {resolveItemImageSrc(selectedItem) ? (
              <div className="aspect-[3/4] w-full overflow-hidden border border-[#EAE8E2] bg-[#EAE8E2]">
                <img
                  src={resolveItemImageSrc(selectedItem)!}
                  alt={selectedItem.name}
                  className="h-full w-full object-cover"
                />
              </div>
            ) : null}

            <div>
              <h2 className="text-xl font-medium text-[#111111]">{selectedItem.name}</h2>
              <p className="mt-1 text-xs text-[#888780]">
                {selectedItem.garment_type} ·{" "}
                {selectedItem.source_type === "AUREN_PURCHASED"
                  ? "Verified AUREN Purchase"
                  : "Personal Wardrobe"}
              </p>
            </div>

            <dl className="grid grid-cols-2 gap-3 border-y border-[#EAE8E2] py-4 text-xs">
              <div>
                <dt className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">Colours</dt>
                <dd className="mt-1 text-[#111111]">
                  {selectedItem.attributes.dominant_colors.join(", ") || "—"}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">Pattern</dt>
                <dd className="mt-1 text-[#111111]">{selectedItem.attributes.pattern}</dd>
              </div>
              <div>
                <dt className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">Silhouette</dt>
                <dd className="mt-1 text-[#111111]">{selectedItem.attributes.silhouette}</dd>
              </div>
              <div>
                <dt className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">Style</dt>
                <dd className="mt-1 text-[#111111]">{selectedItem.attributes.style}</dd>
              </div>
              <div>
                <dt className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">Material</dt>
                <dd className="mt-1 text-[#111111]">
                  {selectedItem.attributes.material
                    ? `${selectedItem.attributes.material}${
                        selectedItem.attributes.material_confirmed ? "" : " (Unconfirmed)"
                      }`
                    : "Unconfirmed"}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">Added</dt>
                <dd className="mt-1 text-[#111111]">
                  {new Date(selectedItem.created_at).toLocaleDateString()}
                </dd>
              </div>
            </dl>

            {selectedItem.notes ? (
              <div className="text-xs text-[#252522]">
                <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">Notes</p>
                <p className="mt-1">{selectedItem.notes}</p>
              </div>
            ) : null}

            {/* Future-compatible sections (no fabricated data) */}
            <div className="space-y-2 border border-[#EAE8E2] bg-[#EAE8E2]/30 p-4 text-xs text-[#888780]">
              <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-[#252522]">
                Connected Intelligence
              </p>
              <p>Outfit Combinations · Care Instructions · Fit Notes · Related AUREN Pieces</p>
            </div>

            <div className="flex gap-3 pt-2">
              <button
                type="button"
                onClick={() => openConfirmDialog(selectedItem)}
                className="flex-1 border border-[#111111] py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-[#111111] hover:bg-[#111111] hover:text-[#F7F6F3]"
              >
                Edit Details
              </button>
              <button
                type="button"
                data-testid="delete-wardrobe-item-button"
                onClick={() => handleDeleteItem(selectedItem)}
                className="inline-flex items-center justify-center gap-1.5 border border-[#792F36]/40 px-4 py-2.5 text-xs uppercase tracking-[0.14em] text-[#792F36] hover:bg-[#792F36] hover:text-[#F7F6F3]"
              >
                <Trash2 className="h-3.5 w-3.5" /> Remove
              </button>
            </div>
          </div>
        </aside>
      ) : null}

      {/* Onboarding Modal (Upload / Camera / Manual / Verified Purchase) */}
      {onboardingOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#111111]/45 p-4">
          <div
            data-testid="wardrobe-onboarding-modal"
            className="w-full max-w-lg border border-[#EAE8E2] bg-[#F7F6F3] p-6 space-y-5 max-h-[90vh] overflow-y-auto"
          >
            <div className="flex items-center justify-between border-b border-[#EAE8E2] pb-3">
              <h2 className="text-lg font-medium text-[#111111]">Add to Wardrobe</h2>
              <button type="button" onClick={() => setOnboardingOpen(false)}>
                <X className="h-5 w-5 text-[#252522]" />
              </button>
            </div>

            <div className="flex border-b border-[#EAE8E2] text-[11px] uppercase tracking-[0.14em]">
              {(
                [
                  ["upload", "Photo / Camera"],
                  ["manual", "Manual Entry"],
                  ["purchase", "AUREN Order"],
                ] as const
              ).map(([tab, label]) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setOnboardingTab(tab)}
                  className={`px-4 py-2 ${
                    onboardingTab === tab
                      ? "border-b-2 border-[#111111] font-medium text-[#111111]"
                      : "text-[#888780]"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {onboardingTab === "upload" ? (
              <div className="space-y-4 text-xs">
                <div>
                  <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                    Optional Garment Name / Hint
                  </label>
                  <input
                    type="text"
                    value={uploadHint}
                    onChange={(e) => setUploadHint(e.target.value)}
                    placeholder="e.g. Navy Linen Overshirt"
                    className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2"
                  />
                </div>

                {!hasConsent ? (
                  <label className="flex items-start gap-2 border border-[#EAE8E2] bg-[#EAE8E2]/40 p-3 text-[11px] text-[#252522]">
                    <input
                      type="checkbox"
                      data-testid="wardrobe-consent-checkbox"
                      checked={consentCheckbox}
                      onChange={(e) => setConsentCheckbox(e.target.checked)}
                      className="mt-0.5"
                    />
                    <span>
                      I consent to AUREN privately storing my garment photographs and analysing garment attributes (WARDROBE_STORAGE).
                    </span>
                  </label>
                ) : null}

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <label className="flex cursor-pointer items-center justify-center gap-2 border border-[#111111] bg-[#111111] py-3 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3]">
                    <Upload className="h-3.5 w-3.5" />
                    <span>{uploading ? "Uploading..." : "Upload Photo"}</span>
                    <input
                      type="file"
                      data-testid="wardrobe-file-input"
                      accept="image/jpeg,image/png,image/webp"
                      className="hidden"
                      disabled={uploading}
                      onChange={(e) => void handleFileUpload(e.target.files?.[0] ?? null)}
                    />
                  </label>
                  <label className="flex cursor-pointer items-center justify-center gap-2 border border-[#252522]/30 py-3 text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                    <Camera className="h-3.5 w-3.5" />
                    <span>Capture Camera</span>
                    <input
                      type="file"
                      accept="image/*"
                      capture="environment"
                      className="hidden"
                      disabled={uploading}
                      onChange={(e) => void handleFileUpload(e.target.files?.[0] ?? null)}
                    />
                  </label>
                </div>
              </div>
            ) : onboardingTab === "manual" ? (
              <form onSubmit={handleManualCreate} className="space-y-3 text-xs">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                      Section *
                    </label>
                    <select
                      value={confCategory}
                      onChange={(e) => setConfCategory(e.target.value)}
                      className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2"
                    >
                      {ALL_SECTIONS.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                      Garment Type *
                    </label>
                    <input
                      type="text"
                      required
                      value={confType}
                      onChange={(e) => setConfType(e.target.value)}
                      placeholder="e.g. Overshirt"
                      className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                    Garment Name *
                  </label>
                  <input
                    type="text"
                    required
                    value={confName}
                    onChange={(e) => setConfName(e.target.value)}
                    placeholder="e.g. Charcoal Wool Overshirt"
                    className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                    Colours (comma separated)
                  </label>
                  <input
                    type="text"
                    value={confColors}
                    onChange={(e) => setConfColors(e.target.value)}
                    placeholder="e.g. Charcoal, Warm White"
                    className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2"
                  />
                </div>
                <button
                  type="submit"
                  className="w-full border border-[#111111] bg-[#111111] py-2.5 text-[11px] font-medium uppercase tracking-[0.16em] text-[#F7F6F3]"
                >
                  Save to Wardrobe
                </button>
              </form>
            ) : (
              <div className="space-y-3 text-xs">
                {paidOrders.length === 0 ? (
                  <p className="text-[#888780]">
                    No confirmed AUREN orders found on your account yet.
                  </p>
                ) : (
                  paidOrders.map((ord) => (
                    <div key={ord.id} className="border border-[#EAE8E2] p-3 space-y-2">
                      <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                        Order {ord.order_number}
                      </p>
                      {ord.items.map((oi) => (
                        <div key={oi.id} className="flex items-center justify-between gap-3">
                          <span>{oi.product_name}{oi.sku ? ` (${oi.sku})` : ""}</span>
                          <button
                            type="button"
                            onClick={async () => {
                              const added = await commerceApi.addVerifiedPurchaseToWardrobe(oi.id);
                              setOnboardingOpen(false);
                              setSelectedItem(added);
                              await loadWardrobe();
                            }}
                            className="inline-flex items-center gap-1 border border-[#111111] px-2.5 py-1 text-[10px] uppercase tracking-[0.12em] text-[#111111]"
                          >
                            <ShoppingBag className="h-3 w-3" /> Add
                          </button>
                        </div>
                      ))}
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>
      ) : null}

      {/* Confirm AI Classification / Edit Modal */}
      {pendingConfirmItem ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#111111]/45 p-4">
          <form
            data-testid="wardrobe-confirm-modal"
            onSubmit={handleConfirmSubmit}
            className="w-full max-w-lg border border-[#EAE8E2] bg-[#F7F6F3] p-6 space-y-4 text-xs max-h-[90vh] overflow-y-auto"
          >
            <div className="flex items-center justify-between border-b border-[#EAE8E2] pb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-[#792F36]" />
                <h2 className="text-base font-medium text-[#111111]">
                  Confirm Garment Classification
                </h2>
              </div>
              <button type="button" onClick={() => setPendingConfirmItem(null)}>
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">Section</label>
                <select
                  value={confCategory}
                  onChange={(e) => setConfCategory(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2"
                >
                  {ALL_SECTIONS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">Garment Type</label>
                <input
                  type="text"
                  required
                  value={confType}
                  onChange={(e) => setConfType(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2"
                />
              </div>
            </div>

            <div>
              <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">Name</label>
              <input
                type="text"
                required
                value={confName}
                onChange={(e) => setConfName(e.target.value)}
                className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">Colours</label>
                <input
                  type="text"
                  value={confColors}
                  onChange={(e) => setConfColors(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2"
                />
              </div>
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">Pattern</label>
                <input
                  type="text"
                  value={confPattern}
                  onChange={(e) => setConfPattern(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">Material (Optional)</label>
                <input
                  type="text"
                  value={confMaterial}
                  onChange={(e) => setConfMaterial(e.target.value)}
                  placeholder="Only if known"
                  className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-2.5 py-2"
                />
              </div>
              <label className="flex items-end gap-2 pb-2 text-[11px] text-[#252522]">
                <input
                  type="checkbox"
                  checked={confMaterialVerified}
                  onChange={(e) => setConfMaterialVerified(e.target.checked)}
                />
                <span>Material confirmed</span>
              </label>
            </div>

            <button
              type="submit"
              data-testid="confirm-classification-submit"
              className="inline-flex w-full items-center justify-center gap-2 border border-[#111111] bg-[#111111] py-2.5 text-[11px] font-medium uppercase tracking-[0.16em] text-[#F7F6F3]"
            >
              <Check className="h-3.5 w-3.5" /> Confirm &amp; Save Garment
            </button>
          </form>
        </div>
      ) : null}

      {/* Create Outfit Modal */}
      {outfitModalOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#111111]/45 p-4">
          <form
            data-testid="create-outfit-modal"
            onSubmit={async (e) => {
              e.preventDefault();
              if (outfitItemIds.length === 0) return;
              await commerceApi.createWardrobeOutfit({
                name: outfitName,
                occasion: outfitOccasion,
                notes: outfitNotes,
                wardrobe_item_ids: outfitItemIds,
              });
              setOutfitModalOpen(false);
              setOutfitName("");
              setOutfitNotes("");
              setOutfitItemIds([]);
              setActiveView("outfits");
              await loadWardrobe();
            }}
            className="w-full max-w-lg border border-[#EAE8E2] bg-[#F7F6F3] p-6 space-y-4 text-xs max-h-[90vh] overflow-y-auto"
          >
            <div className="flex items-center justify-between border-b border-[#EAE8E2] pb-3">
              <h2 className="text-base font-medium text-[#111111]">Compose Outfit</h2>
              <button type="button" onClick={() => setOutfitModalOpen(false)}>
                <X className="h-4 w-4" />
              </button>
            </div>
            <div>
              <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">Outfit Name *</label>
              <input
                type="text"
                required
                value={outfitName}
                onChange={(e) => setOutfitName(e.target.value)}
                placeholder="e.g. Saturday Gallery Look"
                className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-[10px] uppercase tracking-[0.14em] text-[#888780]">Occasion</label>
              <input
                type="text"
                value={outfitOccasion}
                onChange={(e) => setOutfitOccasion(e.target.value)}
                className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2"
              />
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780] mb-2">
                Select Wardrobe Pieces *
              </p>
              <div className="max-h-44 overflow-y-auto space-y-1.5 border border-[#EAE8E2] p-2">
                {items.map((it) => (
                  <label key={it.id} className="flex items-center gap-2 text-xs">
                    <input
                      type="checkbox"
                      checked={outfitItemIds.includes(it.id)}
                      onChange={(e) => {
                        setOutfitItemIds((prev) =>
                          e.target.checked ? [...prev, it.id] : prev.filter((id) => id !== it.id)
                        );
                      }}
                    />
                    <span>{it.name} ({it.category})</span>
                  </label>
                ))}
              </div>
            </div>
            <button
              type="submit"
              disabled={outfitItemIds.length === 0}
              className="w-full border border-[#111111] bg-[#111111] py-2.5 text-[11px] font-medium uppercase tracking-[0.16em] text-[#F7F6F3] disabled:opacity-40"
            >
              Save Outfit
            </button>
          </form>
        </div>
      ) : null}
    </div>
  );
}
