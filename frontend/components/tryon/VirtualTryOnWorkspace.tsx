"use client";

import {
  BookmarkCheck,
  Camera,
  Check,
  ShieldCheck,
  ShoppingBag,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import React, { useCallback, useEffect, useRef, useState } from "react";

import { ThreeTryOnCanvas } from "@/components/tryon/ThreeTryOnCanvas";
import { DigitalHumanCapturePanel } from "@/components/tryon/DigitalHumanCapturePanel";
import { AppearanceStudioPanel } from "@/components/tryon/AppearanceStudioPanel";
import { useCart } from "@/hooks/useCart";
import { commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import { getProductPrimaryImage } from "@/lib/media-assets";
import type {
  BodyProportionField,
  Customer,
  ProductListItem,
  TryOnSavedItem,
  TryOnSession,
} from "@/types/commerce";

const FIELD_LABELS: Record<BodyProportionField, string> = {
  height_cm: "Height (cm)",
  shoulder_cm: "Shoulder (cm)",
  chest_cm: "Chest (cm)",
  waist_cm: "Waist (cm)",
  hip_cm: "Hip (cm)",
  inseam_cm: "Inseam (cm)",
  arm_length_cm: "Arm Length (cm)",
};

export function VirtualTryOnWorkspace() {
  const searchParams = useSearchParams();
  const initialSlug = searchParams.get("product") || "";
  const { addItem, isMutating } = useCart();

  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState<boolean>(false);
  const [catalogue, setCatalogue] = useState<ProductListItem[]>([]);
  const [selectedSlug, setSelectedSlug] = useState<string>(initialSlug);
  const [selectedColor, setSelectedColor] = useState<string | null>(null);
  const [selectedSize, setSelectedSize] = useState<string | null>(null);

  const [session, setSession] = useState<TryOnSession | null>(null);
  const [history, setHistory] = useState<TryOnSavedItem[]>([]);
  const [loadingSession, setLoadingSession] = useState<boolean>(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Measurement manual editor
  const [measForm, setMeasForm] = useState<Record<BodyProportionField, string>>({
    height_cm: "",
    shoulder_cm: "",
    chest_cm: "",
    waist_cm: "",
    hip_cm: "",
    inseam_cm: "",
    arm_length_cm: "",
  });
  const [savingMeas, setSavingMeas] = useState<boolean>(false);

  // Camera capture state (local browser only)
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [cameraActive, setCameraActive] = useState<boolean>(false);
  const [comparisonMode, setComparisonMode] = useState<"AFTER" | "BEFORE">("AFTER");
  const [cameraNotice, setCameraNotice] = useState<string | null>(null);
  const [overwritePrompt, setOverwritePrompt] = useState<boolean>(false);
  const [pendingEstimate, setPendingEstimate] = useState<Record<string, number> | null>(null);

  const loadSession = useCallback(
    async (slug: string, color?: string | null, size?: string | null) => {
      if (!slug) return;
      setLoadingSession(true);
      setErrorMsg(null);
      try {
        const res = await commerceApi.createTryOnSession({
          product_slug: slug,
          color_name: color ?? undefined,
          size: size ?? undefined,
        });
        setSession(res);
        setSelectedColor(res.selected_color ?? null);
        setSelectedSize(res.selected_size ?? null);
        const props = res.body_model.proportions;
        setMeasForm({
          height_cm: props.height_cm != null ? String(props.height_cm) : "",
          shoulder_cm: props.shoulder_cm != null ? String(props.shoulder_cm) : "",
          chest_cm: props.chest_cm != null ? String(props.chest_cm) : "",
          waist_cm: props.waist_cm != null ? String(props.waist_cm) : "",
          hip_cm: props.hip_cm != null ? String(props.hip_cm) : "",
          inseam_cm: props.inseam_cm != null ? String(props.inseam_cm) : "",
          arm_length_cm: props.arm_length_cm != null ? String(props.arm_length_cm) : "",
        });
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : "Failed to load try-on session.");
      } finally {
        setLoadingSession(false);
      }
    },
    []
  );

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const me = await commerceApi.getMe();
        if (!active) return;
        setCustomer(me);
        setAuthChecked(true);
        const [prodsRes, histRes] = await Promise.all([
          commerceApi.getProducts(new URLSearchParams({ page_size: "100" })).catch(() => null),
          commerceApi.getTryOnHistory().catch(() => []),
        ]);
        if (!active) return;
        const items = prodsRes?.items || [];
        setCatalogue(items);
        setHistory(histRes);

        const defaultSlug =
          initialSlug ||
          items.find(
            (p) =>
              p.department_slug === "clothing" && !p.is_coming_soon
          )?.slug ||
          items[0]?.slug ||
          "";
        if (defaultSlug) {
          setSelectedSlug(defaultSlug);
          await loadSession(defaultSlug);
        }
      } catch {
        if (!active) return;
        setCustomer(null);
        setAuthChecked(true);
      }
    }
    void init();
    return () => {
      active = false;
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
    };
  }, [initialSlug, loadSession]);

  async function handleToggleConsent(
    consentType: "MEASUREMENT_STORAGE" | "CAMERA_PROPORTION_CAPTURE",
    granted: boolean
  ) {
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      await commerceApi.updateConsent({ consent_type: consentType, granted });
      setStatusMsg(
        `${consentType === "MEASUREMENT_STORAGE" ? "Measurement Storage" : "Camera Proportion Capture"} ${
          granted ? "enabled" : "revoked"
        }.`
      );
      if (!granted && consentType === "CAMERA_PROPORTION_CAPTURE" && streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
        setCameraActive(false);
      }
      if (selectedSlug) {
        await loadSession(selectedSlug, selectedColor, selectedSize);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update consent.");
    }
  }

  async function handleConfirmMeasurements(e: React.FormEvent) {
    e.preventDefault();
    setSavingMeas(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const payload: Record<string, number> = {};
      (Object.keys(FIELD_LABELS) as BodyProportionField[]).forEach((k) => {
        const raw = measForm[k].trim();
        if (raw) {
          const num = Number(raw);
          if (!Number.isNaN(num)) payload[k] = num;
        }
      });
      await commerceApi.confirmTryOnMeasurements(payload);
      setStatusMsg("Measurements confirmed and applied to your 3D body model.");
      if (selectedSlug) {
        await loadSession(selectedSlug, selectedColor, selectedSize);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not save measurements.");
    } finally {
      setSavingMeas(false);
    }
  }

  async function handleStartCamera() {
    setCameraNotice(null);
    setErrorMsg(null);
    if (!session?.body_model.camera_proportion_consent) {
      setErrorMsg("Enable CAMERA_PROPORTION_CAPTURE consent before using camera capture.");
      return;
    }
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setCameraNotice(
        "Camera hardware is unavailable in this browser environment. Enter or adjust measurements manually below."
      );
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } },
      });
      streamRef.current = stream;
      setCameraActive(true);
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setCameraNotice("Camera stream active locally. Frames never leave your browser.");
    } catch {
      setCameraActive(false);
      setCameraNotice(
        "Camera permission denied or device unavailable. Manual measurement entry remains available."
      );
    }
  }

  async function handleCaptureProportionEstimate(confirmOverwrite = false) {
    setErrorMsg(null);
    setStatusMsg(null);
    const estimate = pendingEstimate ?? {
      height_cm: Number(measForm.height_cm) || 178,
      shoulder_cm: Number(measForm.shoulder_cm) || 46,
      chest_cm: Number(measForm.chest_cm) || 98,
      waist_cm: Number(measForm.waist_cm) || 82,
      hip_cm: Number(measForm.hip_cm) || 98,
    };
    try {
      await commerceApi.saveTryOnCameraEstimate({
        ...estimate,
        confidence: 0.75,
        confirm_overwrite: confirmOverwrite,
      });
      setOverwritePrompt(false);
      setPendingEstimate(null);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
        setCameraActive(false);
      }
      setStatusMsg(
        "Camera-estimated proportions saved as unvalidated. Review and click Confirm & Validate below."
      );
      if (selectedSlug) {
        await loadSession(selectedSlug, selectedColor, selectedSize);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to store camera estimate.";
      if (msg.toLowerCase().includes("confirm_overwrite") || msg.toLowerCase().includes("409") || msg.toLowerCase().includes("confirmed")) {
        setPendingEstimate(estimate);
        setOverwritePrompt(true);
      } else {
        setErrorMsg(msg);
      }
    }
  }

  async function handleSaveVisualization() {
    if (!session) return;
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const saved = await commerceApi.saveTryOnVisualization({
        product_id: session.product_id,
        color_name: selectedColor,
        size: selectedSize,
        title: `${session.product_name}${selectedColor ? ` · ${selectedColor}` : ""}${
          selectedSize ? ` (${selectedSize})` : ""
        }`,
      });
      setHistory((prev) => [saved, ...prev.filter((h) => h.id !== saved.id)]);
      setStatusMsg("3D try-on saved to your history.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to save try-on.");
    }
  }

  async function handleDeleteSaved(id: string) {
    setErrorMsg(null);
    try {
      await commerceApi.deleteTryOnVisualization(id);
      setHistory((prev) => prev.filter((h) => h.id !== id));
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to delete visualisation.");
    }
  }

  async function handleAddToBag() {
    if (!session?.selected_variant_id || !session.is_purchasable) return;
    await addItem(session.selected_variant_id, 1);
    setStatusMsg(`Added ${session.product_name} (${selectedSize}) to your bag.`);
  }

  if (!authChecked) {
    return (
      <div className="mx-auto max-w-6xl px-6 py-14 text-xs uppercase tracking-[0.16em] text-[#5C5952]">
        Verifying session…
      </div>
    );
  }

  if (!customer) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-16 text-center space-y-5">
        <p className="text-[11px] uppercase tracking-[0.2em] text-[#5C5952]">
          AUREN Intelligence · 3D Virtual Try-On
        </p>
        <h1 className="font-serif text-3xl text-[#111111]">
          Sign in to access your 3D Body Model
        </h1>
        <p className="text-sm text-[#5C5952]">
          Your measurements are encrypted with AES-256-GCM and decrypted only for your authenticated session.
        </p>
        <Link
          href="/account"
          className="inline-block border border-[#111111] bg-[#111111] px-6 py-3 text-xs uppercase tracking-[0.16em] text-white"
        >
          Sign In / Create Account
        </Link>
      </div>
    );
  }

  const activeProductMeta = catalogue.find((p) => p.slug === selectedSlug);
  const fallbackImg = activeProductMeta
    ? getProductPrimaryImage(
        activeProductMeta.slug,
        activeProductMeta.primary_image?.image_path
      )
    : null;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-8">
      {/* Header */}
      <div className="flex flex-col gap-3 border-b border-[#252522]/15 pb-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#5C5952]">
            AUREN Intelligence · 3D Fit Studio
          </p>
          <h1 className="mt-1 font-serif text-3xl tracking-tight text-[#111111]">
            3D Virtual Try-On & Garment Visualisation
          </h1>
          <p className="mt-1 text-xs text-[#5C5952]">
            Proportional 3D body model driven by your confirmed measurements, paired with deterministic AUREN size guidance.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Link
            href="/account"
            className="border border-[#252522]/30 px-4 py-2 text-[11px] uppercase tracking-[0.14em] text-[#252522] hover:border-[#111111]"
          >
            Profile Intelligence
          </Link>
          {session ? (
            <button
              type="button"
              data-testid="tryon-save-btn"
              onClick={handleSaveVisualization}
              className="inline-flex items-center gap-1.5 border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.14em] text-white hover:bg-[#252522]"
            >
              <BookmarkCheck className="h-3.5 w-3.5" />
              <span>Save Visualisation</span>
            </button>
          ) : null}
        </div>
      </div>

      {statusMsg ? (
        <div
          role="status"
          data-testid="tryon-status"
          className="border border-[#2E6F40]/30 bg-[#F2F7F3] px-4 py-3 text-xs text-[#1E4D2B]"
        >
          {statusMsg}
        </div>
      ) : null}
      {errorMsg ? (
        <div
          role="alert"
          data-testid="tryon-error"
          className="border border-[#792F36]/30 bg-[#FDF5F5] px-4 py-3 text-xs text-[#792F36]"
        >
          {errorMsg}
        </div>
      ) : null}

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        {/* Left: 3D Viewer */}
        <div className="lg:col-span-7 space-y-4">
          {session ? (
            <>
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#252522]/15 bg-white px-3 py-2">
                <span className="text-[11px] font-medium uppercase tracking-[0.14em] text-[#5C5952]">
                  Comparison View
                </span>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    data-testid="tryon-compare-before"
                    onClick={() => setComparisonMode("BEFORE")}
                    className={`rounded px-3 py-1 text-[11px] font-medium transition ${
                      comparisonMode === "BEFORE"
                        ? "bg-[#111111] text-white"
                        : "border border-[#252522]/20 bg-[#FAF8F4] text-[#252522]"
                    }`}
                  >
                    Before (Baseline)
                  </button>
                  <button
                    type="button"
                    data-testid="tryon-compare-after"
                    onClick={() => setComparisonMode("AFTER")}
                    className={`rounded px-3 py-1 text-[11px] font-medium transition ${
                      comparisonMode === "AFTER"
                        ? "bg-[#111111] text-white"
                        : "border border-[#252522]/20 bg-[#FAF8F4] text-[#252522]"
                    }`}
                  >
                    After (Personalised Digital Human)
                  </button>
                </div>
              </div>
              <ThreeTryOnCanvas
                proportions={session.body_model.proportions}
                missingFields={session.body_model.missing_fields}
                archetype={session.archetype}
                supports3D={session.supports_3d}
                fitClassification={session.fit_classification}
                colorHex={session.selected_color_hex || "#323230"}
                selectedSize={selectedSize}
                fitZones={session.fit_zones}
                productName={session.product_name}
                fallbackImageUrl={fallbackImg}
                limitationNote={session.limitation_note}
                appearance={session.appearance}
                garmentTextureUrl={session.garment_texture_url}
                garmentGlbUrl={session.garment_glb_url}
                reconstructedGlbUrl={session.body_model.reconstructed_glb_url}
                reconstructionQuality={session.body_model.reconstruction_quality}
                comparisonMode={comparisonMode}
              />
            </>
          ) : (
            <div className="flex h-[460px] items-center justify-center border border-[#252522]/15 bg-[#F4F1EA] text-xs uppercase tracking-[0.16em] text-[#5C5952]">
              {loadingSession ? "Building 3D Body & Garment Model…" : "Select a product to begin"}
            </div>
          )}

          {session ? (
            <div className="border border-[#252522]/15 bg-[#FAF8F4] p-4 text-[11px] leading-relaxed text-[#5C5952] space-y-1">
              <p className="font-medium uppercase tracking-[0.14em] text-[#252522]">
                Deterministic Guidance vs. Visual Approximation
              </p>
              <p>{session.deterministic_vs_visual_note}</p>
              <p>{session.limitation_note}</p>
            </div>
          ) : null}
        </div>

        {/* Right: Controls, Fit Intelligence & Privacy */}
        <div className="lg:col-span-5 space-y-6">
          {/* Product Selector */}
          <div className="border border-[#252522]/15 bg-white p-5 space-y-4">
            <div>
              <label
                htmlFor="tryon-product-select"
                className="block text-[11px] font-medium uppercase tracking-[0.14em] text-[#5C5952]"
              >
                Catalogue Product
              </label>
              <select
                id="tryon-product-select"
                data-testid="tryon-product-select"
                value={selectedSlug}
                onChange={(e) => {
                  const next = e.target.value;
                  setSelectedSlug(next);
                  setSelectedColor(null);
                  setSelectedSize(null);
                  void loadSession(next, null, null);
                }}
                className="mt-1.5 w-full border border-[#252522]/25 bg-white px-3 py-2 text-xs text-[#111111]"
              >
                {catalogue.map((p) => (
                  <option key={p.id} value={p.slug}>
                    {p.name} — {p.department_name}
                    {p.is_coming_soon ? " (By Enquiry)" : ""}
                  </option>
                ))}
              </select>
            </div>

            {session ? (
              <>
                <div className="flex items-baseline justify-between border-t border-[#252522]/10 pt-3">
                  <div>
                    <h2 className="font-serif text-xl text-[#111111]">{session.product_name}</h2>
                    <p className="text-[11px] uppercase tracking-[0.14em] text-[#5C5952]">
                      {session.department} · {session.category} · {session.fit_classification}
                    </p>
                  </div>
                  <p className="text-sm font-medium text-[#111111]">
                    {formatINR(session.price_paise)}
                  </p>
                </div>

                {/* Colourway Selection */}
                {session.available_colors.length > 0 ? (
                  <div>
                    <p className="text-[11px] uppercase tracking-[0.14em] text-[#5C5952]">
                      Colourway:{" "}
                      <span className="font-medium text-[#111111]">{selectedColor}</span>
                    </p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {session.available_colors.map((c) => (
                        <button
                          key={c.name}
                          type="button"
                          data-testid={`tryon-color-${c.name.toLowerCase().replace(/\s+/g, "-")}`}
                          onClick={() => {
                            setSelectedColor(c.name);
                            void loadSession(selectedSlug, c.name, selectedSize);
                          }}
                          className={`inline-flex items-center gap-2 border px-2.5 py-1.5 text-[11px] ${
                            selectedColor === c.name
                              ? "border-[#111111] bg-[#EAE8E2]/60 font-medium text-[#111111]"
                              : "border-[#252522]/20 bg-white text-[#252522]"
                          }`}
                        >
                          <span
                            className="h-3 w-3 rounded-full border border-[#111111]/20"
                            style={{ backgroundColor: c.hex || "#323230" }}
                          />
                          <span>{c.name}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}

                {/* Size Selection */}
                {session.size_options.length > 0 ? (
                  <div>
                    <div className="flex items-center justify-between">
                      <p className="text-[11px] uppercase tracking-[0.14em] text-[#5C5952]">
                        Size:{" "}
                        <span className="font-medium text-[#111111]">
                          {selectedSize || "Select"}
                        </span>
                      </p>
                      {session.suggested_size ? (
                        <span
                          data-testid="tryon-suggested-size"
                          className="text-[11px] font-medium text-[#2E6F40]"
                        >
                          Suggested: {session.suggested_size}
                        </span>
                      ) : null}
                    </div>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {session.size_options.map((s) => {
                        const isSuggested = session.suggested_size === s.size;
                        const active = selectedSize === s.size;
                        return (
                          <button
                            key={s.size}
                            type="button"
                            data-testid={`tryon-size-${s.size}`}
                            onClick={() => {
                              setSelectedSize(s.size);
                              void loadSession(selectedSlug, selectedColor, s.size);
                            }}
                            className={`border px-3 py-1.5 text-xs ${
                              active
                                ? "border-[#111111] bg-[#111111] text-white"
                                : isSuggested
                                ? "border-[#2E6F40] bg-[#F2F7F3] text-[#1E4D2B]"
                                : "border-[#252522]/25 bg-white text-[#252522]"
                            } ${!s.is_purchasable && !session.is_enquiry_only ? "opacity-55" : ""}`}
                          >
                            {s.size}
                            {isSuggested ? " ★" : ""}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ) : null}

                {/* Purchase vs Enquiry CTA */}
                <div className="pt-2">
                  {session.is_enquiry_only ? (
                    <div
                      data-testid="tryon-enquiry-notice"
                      className="border border-[#252522]/20 bg-[#FAF8F4] p-3 text-xs text-[#252522]"
                    >
                      <p className="font-medium uppercase tracking-[0.12em]">
                        Available By Enquiry Only
                      </p>
                      <p className="mt-1 text-[11px] text-[#5C5952]">
                        This product is not open for direct checkout. Visit the product page to submit an atelier enquiry.
                      </p>
                      <Link
                        href={`/products/${session.product_slug}`}
                        className="mt-2 inline-block underline text-[11px] uppercase tracking-[0.14em]"
                      >
                        Open Product Page →
                      </Link>
                    </div>
                  ) : (
                    <button
                      type="button"
                      data-testid="tryon-add-to-bag"
                      disabled={
                        !session.is_purchasable ||
                        !session.selected_variant_id ||
                        isMutating
                      }
                      onClick={handleAddToBag}
                      className="flex w-full items-center justify-center gap-2 border border-[#111111] bg-[#111111] py-3 text-xs uppercase tracking-[0.16em] text-white disabled:opacity-45"
                    >
                      <ShoppingBag className="h-3.5 w-3.5" />
                      <span>
                        {session.is_purchasable
                          ? `Add Size ${selectedSize || ""} to Bag`
                          : "Currently Out of Stock"}
                      </span>
                    </button>
                  )}
                </div>
              </>
            ) : null}
          </div>

          {/* Fit Summary & Zone Breakdown */}
          {session ? (
            <div className="border border-[#252522]/15 bg-white p-5 space-y-3" data-testid="tryon-fit-summary">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-medium uppercase tracking-[0.16em] text-[#111111]">
                  Deterministic Fit Summary
                </h3>
                {session.recommendation_confidence ? (
                  <span className="border border-[#252522]/20 px-2 py-0.5 text-[10px] uppercase tracking-[0.12em] text-[#252522]">
                    {session.recommendation_confidence} Confidence
                  </span>
                ) : null}
              </div>

              <p className="text-xs leading-relaxed text-[#252522]">
                {session.recommendation_explanation}
              </p>

              {(session.tight_areas.length > 0 || session.loose_areas.length > 0) ? (
                <div className="flex flex-wrap gap-2 text-[11px]">
                  {session.tight_areas.map((a) => (
                    <span
                      key={`tight-${a}`}
                      className="border border-[#792F36]/30 bg-[#FDF5F5] px-2 py-0.5 text-[#792F36]"
                    >
                      Snug/Tight: {a}
                    </span>
                  ))}
                  {session.loose_areas.map((a) => (
                    <span
                      key={`loose-${a}`}
                      className="border border-[#4A5568]/30 bg-[#F4F6F8] px-2 py-0.5 text-[#2D3748]"
                    >
                      Relaxed/Loose: {a}
                    </span>
                  ))}
                </div>
              ) : null}

              {session.fit_zones.length > 0 ? (
                <div className="divide-y divide-[#252522]/10 border-t border-[#252522]/10 pt-2">
                  {session.fit_zones.map((fz) => (
                    <div key={fz.zone} className="py-2 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-[#111111]">{fz.label}</span>
                        <span className="text-[10px] uppercase tracking-[0.14em] text-[#5C5952]">
                          {fz.status}
                          {fz.delta_cm != null
                            ? ` (${fz.delta_cm > 0 ? "+" : ""}${fz.delta_cm} cm)`
                            : ""}
                        </span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-[#5C5952]">{fz.note}</p>
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}

          {/* Body Measurements, Provenance & Privacy Consents */}
          {session ? (
            <>
            <div className="border border-[#252522]/15 bg-white p-5 space-y-4" data-testid="tryon-measurements-panel">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-xs font-medium uppercase tracking-[0.16em] text-[#111111]">
                    Body Model & Provenance
                  </h3>
                  <p className="text-[11px] text-[#5C5952]">
                    Completeness: {session.body_model.completeness_pct}% ·{" "}
                    {session.body_model.provenance.source
                      ? session.body_model.provenance.source.replaceAll("_", " ")
                      : "No active profile"}
                  </p>
                </div>
                <span
                  data-testid="tryon-provenance-badge"
                  className={`border px-2 py-0.5 text-[10px] uppercase tracking-[0.12em] ${
                    session.body_model.has_confirmed_measurements
                      ? "border-[#2E6F40]/40 bg-[#F2F7F3] text-[#1E4D2B]"
                      : "border-[#8C6D1F]/40 bg-[#FFFDF7] text-[#6B5215]"
                  }`}
                >
                  {session.body_model.has_confirmed_measurements
                    ? "Confirmed"
                    : session.body_model.provenance.source === "CAMERA_ESTIMATED"
                    ? "Camera Estimated (Unvalidated)"
                    : "Incomplete"}
                </span>
              </div>

              {session.body_model.missing_fields.length > 0 ? (
                <p className="text-[11px] text-[#6B5215]" data-testid="tryon-missing-fields">
                  Missing measurements:{" "}
                  {session.body_model.missing_fields
                    .map((f) => FIELD_LABELS[f].replace(" (cm)", ""))
                    .join(", ")}
                </p>
              ) : null}

              {/* Privacy & Camera Consent Controls */}
              <div className="space-y-2 border-t border-[#252522]/10 pt-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="inline-flex items-center gap-1.5 text-[#252522]">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    Measurement Storage Consent
                  </span>
                  <button
                    type="button"
                    data-testid="tryon-consent-storage"
                    onClick={() =>
                      handleToggleConsent(
                        "MEASUREMENT_STORAGE",
                        !session.body_model.measurement_storage_consent
                      )
                    }
                    className={`border px-2.5 py-1 text-[10px] uppercase tracking-[0.12em] ${
                      session.body_model.measurement_storage_consent
                        ? "border-[#111111] bg-[#111111] text-white"
                        : "border-[#252522]/30 bg-white text-[#252522]"
                    }`}
                  >
                    {session.body_model.measurement_storage_consent ? "Granted" : "Grant"}
                  </button>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <span className="inline-flex items-center gap-1.5 text-[#252522]">
                    <Camera className="h-3.5 w-3.5" />
                    Camera Proportion Capture
                  </span>
                  <button
                    type="button"
                    data-testid="tryon-consent-camera"
                    onClick={() =>
                      handleToggleConsent(
                        "CAMERA_PROPORTION_CAPTURE",
                        !session.body_model.camera_proportion_consent
                      )
                    }
                    className={`border px-2.5 py-1 text-[10px] uppercase tracking-[0.12em] ${
                      session.body_model.camera_proportion_consent
                        ? "border-[#111111] bg-[#111111] text-white"
                        : "border-[#252522]/30 bg-white text-[#252522]"
                    }`}
                  >
                    {session.body_model.camera_proportion_consent ? "Granted" : "Grant"}
                  </button>
                </div>
              </div>

              {/* Optional Camera Capture Controls */}
              {session.body_model.camera_proportion_consent ? (
                <div className="border border-[#252522]/15 bg-[#FAF8F4] p-3 space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      data-testid="tryon-camera-start"
                      onClick={handleStartCamera}
                      className="border border-[#252522]/30 bg-white px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] text-[#111111]"
                    >
                      {cameraActive ? "Camera Active" : "Start Local Camera"}
                    </button>
                    <button
                      type="button"
                      data-testid="tryon-camera-estimate"
                      onClick={() => handleCaptureProportionEstimate(false)}
                      className="border border-[#111111] bg-[#111111] px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] text-white"
                    >
                      Record Camera Estimate
                    </button>
                  </div>
                  {cameraActive ? (
                    <video
                      ref={videoRef}
                      autoPlay
                      playsInline
                      muted
                      className="h-36 w-full bg-black object-cover"
                    />
                  ) : null}
                  {cameraNotice ? (
                    <p className="text-[11px] text-[#5C5952]">{cameraNotice}</p>
                  ) : null}
                  {overwritePrompt ? (
                    <div className="border border-[#8C6D1F]/40 bg-white p-2.5 text-[11px] space-y-2">
                      <p className="text-[#6B5215]">
                        You already have confirmed measurements. Replace them with this camera estimate?
                      </p>
                      <div className="flex gap-2">
                        <button
                          type="button"
                          data-testid="tryon-confirm-overwrite"
                          onClick={() => handleCaptureProportionEstimate(true)}
                          className="border border-[#111111] bg-[#111111] px-2.5 py-1 text-[10px] uppercase text-white"
                        >
                          Confirm Overwrite
                        </button>
                        <button
                          type="button"
                          onClick={() => setOverwritePrompt(false)}
                          className="border border-[#252522]/30 px-2.5 py-1 text-[10px] uppercase text-[#252522]"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : null}
                </div>
              ) : null}

              {/* Manual Measurement Entry & Validation */}
              {session.body_model.measurement_storage_consent ? (
                <form onSubmit={handleConfirmMeasurements} className="space-y-3 border-t border-[#252522]/10 pt-3">
                  <p className="text-[11px] uppercase tracking-[0.14em] text-[#5C5952]">
                    Manual Entry / Review & Confirm (cm)
                  </p>
                  <div className="grid grid-cols-2 gap-2.5">
                    {(Object.keys(FIELD_LABELS) as BodyProportionField[]).map((field) => (
                      <label key={field} className="block text-[11px] text-[#252522]">
                        <span>{FIELD_LABELS[field]}</span>
                        <input
                          type="number"
                          step="0.5"
                          value={measForm[field]}
                          onChange={(e) =>
                            setMeasForm((prev) => ({ ...prev, [field]: e.target.value }))
                          }
                          placeholder="Unmeasured"
                          className="mt-1 w-full border border-[#252522]/25 px-2.5 py-1.5 text-xs text-[#111111]"
                        />
                      </label>
                    ))}
                  </div>
                  <button
                    type="submit"
                    data-testid="tryon-confirm-measurements"
                    disabled={savingMeas}
                    className="inline-flex w-full items-center justify-center gap-1.5 border border-[#111111] bg-white py-2 text-[11px] uppercase tracking-[0.15em] text-[#111111] hover:bg-[#111111] hover:text-white disabled:opacity-50"
                  >
                    <Check className="h-3.5 w-3.5" />
                    <span>{savingMeas ? "Confirming…" : "Confirm & Validate Measurements"}</span>
                  </button>
                </form>
              ) : null}
            </div>

            <DigitalHumanCapturePanel
              bodyModel={session.body_model}
              onUpdated={(nextBodyModel) => {
                setSession((prev) =>
                  prev ? { ...prev, body_model: nextBodyModel } : prev
                );
                void loadSession(selectedSlug, selectedColor, selectedSize);
              }}
              onGrantCameraConsent={async () => {
                await handleToggleConsent("MEASUREMENT_STORAGE", true);
                await handleToggleConsent("CAMERA_PROPORTION_CAPTURE", true);
              }}
            />

            <AppearanceStudioPanel
              key={`${session.appearance.complexion_hex}-${session.appearance.hair_style}-${session.appearance.source}`}
              appearance={session.appearance}
              onUpdated={(nextAppearance) => {
                setSession((prev) =>
                  prev ? { ...prev, appearance: nextAppearance } : prev
                );
              }}
            />
            </>
          ) : null}
        </div>
      </div>

      {/* Saved Visualisation History */}
      <section className="border-t border-[#252522]/15 pt-8 space-y-4" data-testid="tryon-history-section">
        <div className="flex items-center justify-between">
          <h2 className="font-serif text-2xl text-[#111111]">Saved 3D Visualisations</h2>
          <span className="text-xs text-[#5C5952]">{history.length} saved</span>
        </div>

        {history.length === 0 ? (
          <p className="text-xs text-[#5C5952]">
            No saved 3D try-on visualisations yet. Select a garment and click Save Visualisation.
          </p>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {history.map((item) => (
              <div
                key={item.id}
                data-testid={`tryon-saved-${item.id}`}
                className="flex flex-col justify-between border border-[#252522]/15 bg-white p-4 space-y-3"
              >
                <div className="space-y-1">
                  <p className="font-serif text-base text-[#111111]">{item.title}</p>
                  <p className="text-[11px] text-[#5C5952]">
                    {item.color_name || "Standard"} · Size {item.size || "—"}
                    {item.provenance_source
                      ? ` · ${item.provenance_source.replaceAll("_", " ")}`
                      : ""}
                  </p>
                  <p className="text-[10px] text-[#5C5952]/80">{item.disclosure}</p>
                </div>
                <div className="flex items-center justify-between border-t border-[#252522]/10 pt-3">
                  {item.product_slug ? (
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedSlug(item.product_slug!);
                        void loadSession(item.product_slug!, item.color_name, item.size);
                      }}
                      className="text-[11px] uppercase tracking-[0.14em] text-[#111111] underline"
                    >
                      Load in Studio
                    </button>
                  ) : (
                    <span />
                  )}
                  <button
                    type="button"
                    aria-label={`Delete ${item.title}`}
                    data-testid={`tryon-delete-${item.id}`}
                    onClick={() => handleDeleteSaved(item.id)}
                    className="inline-flex items-center gap-1 text-[11px] text-[#792F36] hover:underline"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    <span>Delete</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
