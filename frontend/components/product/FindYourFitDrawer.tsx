"use client";

import { Camera, ChevronDown, Ruler, ShieldCheck, X } from "lucide-react";
import Link from "next/link";
import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import { DigitalHumanCapturePanel } from "@/components/tryon/DigitalHumanCapturePanel";
import { ThreeTryOnCanvas } from "@/components/tryon/ThreeTryOnCanvas";
import { commerceApi } from "@/lib/api-client";
import type {
  BodyModelResponse,
  FitRecommendationResult,
  ProductFitGuide,
} from "@/types/commerce";

interface FindYourFitDrawerProps {
  open: boolean;
  onClose: () => void;
  productSlug: string;
  productName: string;
  isComingSoon: boolean;
  onSelectSize?: (size: string) => void;
}

const FIT_BADGE_LABELS: Record<string, string> = {
  SLIM: "Slim Fit",
  REGULAR: "Regular Fit",
  RELAXED: "Relaxed Fit",
  OVERSIZED: "Oversized Cut",
};

export function FindYourFitDrawer({
  open,
  onClose,
  productSlug,
  productName,
  isComingSoon,
  onSelectSize,
}: FindYourFitDrawerProps) {
  const [guide, setGuide] = useState<ProductFitGuide | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [tab, setTab] = useState<"guide" | "finder">("guide");
  const [inputs, setInputs] = useState<Record<string, string>>({});
  const [rec, setRec] = useState<FitRecommendationResult | null>(null);
  const [recError, setRecError] = useState<string | null>(null);
  const [computing, setComputing] = useState<boolean>(false);

  const [bodyModel, setBodyModel] = useState<BodyModelResponse | null>(null);
  const [authMissing, setAuthMissing] = useState<boolean>(false);
  const [approvingProfile, setApprovingProfile] = useState<boolean>(false);
  const [headerOffsetPx, setHeaderOffsetPx] = useState<number>(64);
  const savedScrollYRef = useRef<number>(0);

  // Compute header bottom offset so the drawer never overlaps primary navigation
  useEffect(() => {
    if (!open) return;
    const measureHeader = () => {
      const hdr = document.querySelector("header");
      if (hdr) {
        const rect = hdr.getBoundingClientRect();
        setHeaderOffsetPx(Math.max(0, Math.round(rect.bottom)));
      }
    };
    measureHeader();
    window.addEventListener("resize", measureHeader);
    return () => window.removeEventListener("resize", measureHeader);
  }, [open]);

  // Body scroll lock + exact scroll position restoration
  useEffect(() => {
    if (!open) return;
    const scrollY = window.scrollY;
    savedScrollYRef.current = scrollY;
    const prev = {
      position: document.body.style.position,
      top: document.body.style.top,
      width: document.body.style.width,
      overflow: document.body.style.overflow,
    };
    document.body.style.position = "fixed";
    document.body.style.top = `-${scrollY}px`;
    document.body.style.width = "100%";
    document.body.style.overflow = "hidden";

    return () => {
      document.body.style.position = prev.position;
      document.body.style.top = prev.top;
      document.body.style.width = prev.width;
      document.body.style.overflow = prev.overflow;
      window.scrollTo(0, savedScrollYRef.current);
    };
  }, [open]);

  // Escape key closure
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  // Fetch size guide + authenticated body model
  useEffect(() => {
    if (!open) return;
    let active = true;
    queueMicrotask(() => {
      if (active) setLoading(true);
    });
    commerceApi
      .getFitGuide(productSlug)
      .then((g) => {
        if (active) {
          setGuide(g);
          setLoading(false);
        }
      })
      .catch(() => {
        if (active) setLoading(false);
      });

    commerceApi
      .getTryOnBodyModel()
      .then((bm) => {
        if (active) {
          setBodyModel(bm);
          setAuthMissing(false);
        }
      })
      .catch(() => {
        if (active) {
          setBodyModel(null);
          setAuthMissing(true);
        }
      });

    return () => {
      active = false;
    };
  }, [open, productSlug]);

  if (!open || typeof document === "undefined") return null;

  async function handleGrantCameraConsents() {
    await commerceApi.updateConsent({
      consent_type: "MEASUREMENT_STORAGE",
      granted: true,
    });
    await commerceApi.updateConsent({
      consent_type: "CAMERA_PROPORTION_CAPTURE",
      granted: true,
    });
    const bm = await commerceApi.getTryOnBodyModel();
    setBodyModel(bm);
  }

  async function handleApproveBodyProfile() {
    if (!bodyModel) return;
    setApprovingProfile(true);
    setRecError(null);
    try {
      const confirmed =
        bodyModel.provenance.source === "CAMERA_ESTIMATED"
          ? await commerceApi.approveReconstruction()
          : await commerceApi.confirmTryOnMeasurements({
              height_cm: bodyModel.proportions.height_cm,
              shoulder_cm: bodyModel.proportions.shoulder_cm,
              chest_cm: bodyModel.proportions.chest_cm,
              waist_cm: bodyModel.proportions.waist_cm,
              hip_cm: bodyModel.proportions.hip_cm,
              inseam_cm: bodyModel.proportions.inseam_cm,
              arm_length_cm: bodyModel.proportions.arm_length_cm,
            });
      setBodyModel(confirmed);
      const fit = await commerceApi.getFitRecommendation(productSlug, {
        use_saved_profile: true,
      });
      setRec(fit);
    } catch (err) {
      setRecError(
        err instanceof Error ? err.message : "Unable to approve body profile."
      );
    } finally {
      setApprovingProfile(false);
    }
  }

  async function handleManualExceptionCompute(e: React.FormEvent) {
    e.preventDefault();
    setRecError(null);
    setComputing(true);
    try {
      const payload: Record<string, number> = {};
      for (const [k, v] of Object.entries(inputs)) {
        const trimmed = v.trim();
        if (trimmed) {
          const num = Number(trimmed);
          if (!Number.isFinite(num)) {
            setRecError(`Enter a valid number in cm for ${k.replace("_cm", "")}.`);
            setComputing(false);
            return;
          }
          payload[k] = num;
        }
      }
      const res = await commerceApi.getFitRecommendation(productSlug, payload);
      setRec(res);
    } catch (err) {
      setRecError(
        err instanceof Error ? err.message : "Unable to calculate fit recommendation."
      );
    } finally {
      setComputing(false);
    }
  }

  const drawerNode = (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="fit-guide-title"
      data-testid="fit-guide-drawer"
      data-testid-backdrop="fit-drawer-backdrop"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      style={{ top: `${headerOffsetPx}px` }}
      className="fixed bottom-0 left-0 right-0 z-[55] flex justify-end bg-[#111111]/45 backdrop-blur-[2px]"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full sm:max-w-lg flex-col bg-[#F7F6F3] text-[#252522] shadow-2xl border-l border-[#EAE8E2]"
      >
        {/* Sticky Drawer Header with visible top-right Close button */}
        <div className="flex shrink-0 items-center justify-between border-b border-[#EAE8E2] bg-[#F7F6F3] px-5 py-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-2 pr-3">
            <Ruler className="h-4 w-4 shrink-0 text-[#111111]" />
            <h2
              id="fit-guide-title"
              className="truncate text-xs font-medium uppercase tracking-[0.16em] text-[#111111]"
            >
              Fit &amp; Size Guidance · {productName}
            </h2>
          </div>
          <button
            type="button"
            data-testid="fit-drawer-close"
            onClick={onClose}
            aria-label="Close size guide"
            className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-[#252522]/25 bg-white text-[#111111] transition hover:border-[#111111] hover:bg-[#111111] hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Drawer Tabs */}
        <div className="flex shrink-0 border-b border-[#EAE8E2] bg-[#F7F6F3] px-5 sm:px-6">
          <button
            type="button"
            data-testid="fit-tab-guide"
            onClick={() => setTab("guide")}
            className={`py-3 pr-6 text-xs font-medium uppercase tracking-[0.14em] ${
              tab === "guide"
                ? "border-b-2 border-[#111111] text-[#111111]"
                : "text-[#888780]"
            }`}
          >
            Size Chart &amp; Fit
          </button>
          <button
            type="button"
            data-testid="fit-tab-finder"
            onClick={() => setTab("finder")}
            className={`py-3 px-4 text-xs font-medium uppercase tracking-[0.14em] ${
              tab === "finder"
                ? "border-b-2 border-[#111111] text-[#111111]"
                : "text-[#888780]"
            }`}
          >
            Guided Video Fit
          </button>
        </div>

        {/* Independently Scrollable Body */}
        <div className="flex-1 overflow-y-auto overscroll-contain p-5 sm:p-6 space-y-6">
          {loading || !guide ? (
            <p className="text-xs text-[#888780]">Loading sizing guidance...</p>
          ) : tab === "guide" ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 border border-[#EAE8E2] bg-[#EAE8E2]/35 p-4">
                <div>
                  <p className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                    Silhouette &amp; Cut
                  </p>
                  <p className="mt-1 text-sm font-medium text-[#111111]">
                    {FIT_BADGE_LABELS[guide.fit_classification] ||
                      guide.fit_classification}
                  </p>
                </div>
                <span className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                  {guide.sizing_system.replace("_", " ")}
                </span>
              </div>

              <p className="text-xs leading-relaxed text-[#252522]">
                {guide.cut_and_fit_notes}
              </p>

              {guide.body_chart.length > 0 ? (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <h3 className="text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                      Body Measurement Guidance (cm)
                    </h3>
                    <span className="text-[10px] text-[#888780]">
                      {guide.has_verified_garment_chart
                        ? "Garment + Body"
                        : "Body Guide Only"}
                    </span>
                  </div>
                  <div className="overflow-x-auto border border-[#EAE8E2]">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b border-[#EAE8E2] bg-[#EAE8E2]/40 text-[10px] uppercase tracking-[0.12em] text-[#888780]">
                        <tr>
                          <th className="px-3 py-2">Size</th>
                          {Object.keys(guide.body_chart[0].measurements).map(
                            (k) => (
                              <th key={k} className="px-3 py-2">
                                {k.replace("_cm", " (cm)")}
                              </th>
                            )
                          )}
                          <th className="px-3 py-2">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#EAE8E2]">
                        {guide.body_chart.map((row) => (
                          <tr key={row.size}>
                            <td className="px-3 py-2 font-medium text-[#111111]">
                              {row.size}
                            </td>
                            {Object.entries(row.measurements).map(([k, val]) => (
                              <td key={k} className="px-3 py-2 text-[#252522]">
                                {Array.isArray(val)
                                  ? `${val[0]}–${val[1]}`
                                  : String(val)}
                              </td>
                            ))}
                            <td className="px-3 py-2 text-[10px] uppercase tracking-[0.1em] text-[#888780]">
                              {guide.is_coming_soon
                                ? "Unavailable"
                                : row.in_stock
                                  ? "In Stock"
                                  : "Out of Stock"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : (
                <div className="border border-[#EAE8E2] p-4 text-xs text-[#888780]">
                  No body-measurement size chart applies to this item.
                </div>
              )}

              <div className="border-t border-[#EAE8E2] pt-4">
                <button
                  type="button"
                  onClick={() => setTab("finder")}
                  className="inline-flex w-full items-center justify-center gap-2 border border-[#111111] bg-[#111111] py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-white"
                >
                  <Camera className="h-3.5 w-3.5" />
                  <span>Start Guided Video Fit Capture</span>
                </button>
              </div>
            </>
          ) : (
            <div className="space-y-5">
              {/* Primary Journey: Agent-Led Guided Video Capture */}
              <div className="border border-[#EAE8E2] bg-white p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                    Agent-Led Guided Video Fit
                  </p>
                  <span className="rounded bg-amber-50 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-amber-800">
                    Experimental Preview
                  </span>
                </div>
                <p className="text-xs leading-relaxed text-[#5C5952]">
                  Capture Front, Side, Rear and 360° frames locally in your
                  browser with height calibration. Low-confidence camera
                  circumferences are excluded from automatic sizing until you
                  review and approve your profile.
                </p>
              </div>

              {authMissing ? (
                <div className="border border-[#252522]/20 bg-white p-4 space-y-3 text-xs">
                  <p className="font-medium text-[#111111]">
                    Sign in to save encrypted camera measurements
                  </p>
                  <p className="text-[#5C5952]">
                    Guided video capture stores AES-256-GCM encrypted body
                    profiles under your consented AUREN account.
                  </p>
                  <Link
                    href="/account"
                    onClick={onClose}
                    className="inline-block border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-white"
                  >
                    Sign In / Create Account
                  </Link>
                </div>
              ) : bodyModel ? (
                <>
                  <DigitalHumanCapturePanel
                    bodyModel={bodyModel}
                    onUpdated={(next) => setBodyModel(next)}
                    onGrantCameraConsent={handleGrantCameraConsents}
                  />

                  {bodyModel.reconstructed_glb_url ? (
                    <div
                      data-testid="drawer-mhr-preview"
                      className="border border-[#EAE8E2] bg-white p-3 space-y-2"
                    >
                      <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                        Reconstructed Digital Human Preview
                      </p>
                      <ThreeTryOnCanvas
                        proportions={bodyModel.proportions}
                        missingFields={bodyModel.missing_fields}
                        archetype="UNSUPPORTED_3D"
                        supports3D={true}
                        fitClassification="REGULAR"
                        colorHex="#d8d2c6"
                        fitZones={[]}
                        productName={productName}
                        limitationNote="Experimental MHR body reconstruction preview."
                        reconstructedGlbUrl={bodyModel.reconstructed_glb_url}
                        reconstructionQuality={bodyModel.reconstruction_quality}
                        compact={true}
                      />
                    </div>
                  ) : null}

                  {/* Per-Measurement Confidence & Auto-Sizing Eligibility */}
                  {bodyModel.measurement_details &&
                  bodyModel.measurement_details.length > 0 ? (
                    <div
                      data-testid="measurement-confidence-table"
                      className="border border-[#EAE8E2] bg-white p-4 space-y-3"
                    >
                      <div className="flex items-center justify-between">
                        <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                          Reconstruction Preview &amp; Confidence
                        </p>
                        <span className="text-[10px] uppercase tracking-wider text-[#5C5952]">
                          {bodyModel.has_confirmed_measurements
                            ? "Approved"
                            : "Awaiting Approval"}
                        </span>
                      </div>
                      <div className="space-y-1.5 text-xs">
                        {bodyModel.measurement_details.map((md) => (
                          <div
                            key={md.field}
                            className="flex items-center justify-between border-b border-[#EAE8E2]/60 py-1.5"
                          >
                            <div>
                              <span className="font-medium text-[#111111]">
                                {md.field.replace("_cm", "")}
                              </span>
                              <span className="ml-2 text-[#5C5952]">
                                {md.value} {md.unit}
                              </span>
                            </div>
                            <div className="flex items-center gap-2 text-[10px]">
                              <span className="text-[#5C5952]">
                                {Math.round(md.confidence * 100)}% conf.
                              </span>
                              <span
                                className={`px-1.5 py-0.5 uppercase tracking-wider ${
                                  md.eligible_for_auto_sizing
                                    ? "bg-emerald-50 text-emerald-800"
                                    : "bg-amber-50 text-amber-800"
                                }`}
                              >
                                {md.eligible_for_auto_sizing
                                  ? "Sizing Ready"
                                  : "Review Req."}
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>

                      {!bodyModel.has_confirmed_measurements ? (
                        <button
                          type="button"
                          data-testid="approve-body-profile-btn"
                          disabled={approvingProfile}
                          onClick={handleApproveBodyProfile}
                          className="inline-flex w-full items-center justify-center gap-2 border border-[#111111] bg-[#111111] py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-white disabled:opacity-50"
                        >
                          <ShieldCheck className="h-3.5 w-3.5" />
                          <span>
                            {approvingProfile
                              ? "Approving Profile..."
                              : "Approve Reconstructed Body Profile"}
                          </span>
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                </>
              ) : null}

              {/* Explicit Manual Tape Exception (Collapsed by default; never primary journey) */}
              {guide.required_measurements.length > 0 ? (
                <details
                  data-testid="manual-tape-exception"
                  className="border border-[#EAE8E2] bg-white p-4 text-xs"
                >
                  <summary className="flex cursor-pointer items-center justify-between font-medium uppercase tracking-[0.12em] text-[#5C5952]">
                    <span>Manual Tape Exception (Validation / Recovery)</span>
                    <ChevronDown className="h-4 w-4" />
                  </summary>
                  <form
                    onSubmit={handleManualExceptionCompute}
                    className="mt-4 space-y-3"
                  >
                    <p className="text-[11px] leading-relaxed text-[#5C5952]">
                      For independent tape-measure validation or when camera
                      capture is unavailable.
                    </p>
                    {guide.measurement_instructions.map((ins) => (
                      <div key={ins.field}>
                        <label
                          htmlFor={`fit-input-${ins.field}`}
                          className="block text-[11px] uppercase tracking-[0.12em] text-[#888780]"
                        >
                          {ins.label}{" "}
                          {guide.required_measurements.includes(ins.field)
                            ? "*"
                            : "(Optional)"}
                        </label>
                        <input
                          id={`fit-input-${ins.field}`}
                          type="number"
                          step="0.1"
                          value={inputs[ins.field] || ""}
                          onChange={(e) =>
                            setInputs((prev) => ({
                              ...prev,
                              [ins.field]: e.target.value,
                            }))
                          }
                          placeholder="e.g. 98"
                          className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs focus:border-[#111111] focus:outline-none"
                        />
                      </div>
                    ))}
                    <button
                      type="submit"
                      disabled={computing}
                      className="w-full border border-[#111111] bg-[#111111] py-2 text-xs font-medium uppercase tracking-[0.14em] text-white"
                    >
                      {computing
                        ? "Calculating..."
                        : "Calculate from Tape Measurements"}
                    </button>
                  </form>
                </details>
              ) : null}

              {recError ? (
                <p role="alert" className="text-xs text-[#792F36]">
                  {recError}
                </p>
              ) : null}

              {rec ? (
                <div
                  data-testid="fit-recommendation-result"
                  className="border border-[#252522]/25 bg-[#EAE8E2]/45 p-4 space-y-2"
                >
                  <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                    <span>Recommendation</span>
                    <span>Confidence: {rec.confidence.replace("_", " ")}</span>
                  </div>
                  {rec.recommended_size ? (
                    <p className="text-base font-medium text-[#111111]">
                      Recommended Size: {rec.recommended_size}
                      {rec.alternative_size
                        ? ` (Alternative: ${rec.alternative_size})`
                        : ""}
                    </p>
                  ) : null}
                  <p className="text-xs leading-relaxed text-[#252522]">
                    {rec.explanation}
                  </p>
                  {rec.recommended_size && !isComingSoon && onSelectSize ? (
                    <button
                      type="button"
                      onClick={() => {
                        onSelectSize(rec.recommended_size!);
                        onClose();
                      }}
                      className="mt-2 border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3]"
                    >
                      Select Size {rec.recommended_size}
                    </button>
                  ) : null}
                </div>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </div>
  );

  return createPortal(drawerNode, document.body);
}
