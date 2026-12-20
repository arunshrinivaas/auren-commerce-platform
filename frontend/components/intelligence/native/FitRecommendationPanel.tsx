"use client";

import { Ruler } from "lucide-react";
import Link from "next/link";
import React, { useCallback, useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type { FitIntelligenceRecommendResult } from "@/types/commerce";

interface FitRecommendationPanelProps {
  productId: string;
  productSlug: string;
  availableSizes: string[];
  onSelectRecommendedSize?: (size: string) => void;
  onOpenDetailedGuide?: () => void;
}

export function FitRecommendationPanel({
  productId,
  productSlug,
  availableSizes,
  onSelectRecommendedSize,
  onOpenDetailedGuide,
}: FitRecommendationPanelProps) {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<FitIntelligenceRecommendResult | null>(
    null
  );
  const [guestFallback, setGuestFallback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFindMySize = useCallback(async (silentOnGuest = false) => {
    setLoading(true);
    setError(null);
    setGuestFallback(null);
    try {
      const res = await commerceApi.fitIntelligenceRecommend({
        product_id: productId,
        product_slug: productSlug,
        fit_preference: "REGULAR",
        use_saved_profile: true,
      });
      setResult(res);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "";
      if (
        msg.toLowerCase().includes("401") ||
        msg.toLowerCase().includes("not authenticated") ||
        msg.toLowerCase().includes("sign in") ||
        msg.toLowerCase().includes("unauthorized")
      ) {
        if (!silentOnGuest) {
          setGuestFallback(
            "Sign in to use your saved measurement profile, or open the size guide for guided video fit."
          );
        }
      } else if (!silentOnGuest) {
        setError(msg || "Unable to compute fit guidance right now.");
      }
    } finally {
      setLoading(false);
    }
  }, [productId, productSlug]);

  useEffect(() => {
    if (availableSizes.length === 0) return;
    let active = true;
    commerceApi
      .fitIntelligenceRecommend({
        product_id: productId,
        product_slug: productSlug,
        fit_preference: "REGULAR",
        use_saved_profile: true,
      })
      .then((res) => {
        if (active) setResult(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [availableSizes.length, productId, productSlug]);

  if (availableSizes.length === 0) return null;

  return (
    <div
      className="border border-[#EAE8E2] bg-[#F7F6F3] p-4"
      data-testid="pdp-fit-panel"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Ruler className="h-3.5 w-3.5 text-[#252522] stroke-[1.5]" />
          <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#111111]">
            Size &amp; Fit Guidance
          </span>
        </div>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => void handleFindMySize(false)}
            disabled={loading}
            data-testid="pdp-find-my-size"
            className="text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111] underline underline-offset-4 hover:text-[#792F36] disabled:opacity-50"
          >
            {loading ? "Checking…" : "Find my size"}
          </button>
          {onOpenDetailedGuide && (
            <button
              type="button"
              onClick={onOpenDetailedGuide}
              className="text-[11px] uppercase tracking-[0.14em] text-[#888780] hover:text-[#111111]"
            >
              Size Chart
            </button>
          )}
        </div>
      </div>

      {error && (
        <p className="mt-2 text-xs text-[#792F36]" role="alert">
          {error}
        </p>
      )}

      {guestFallback && (
        <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-[#EAE8E2] pt-2.5 text-xs text-[#5A5852]">
          <span>{guestFallback}</span>
          {onOpenDetailedGuide && (
            <button
              type="button"
              onClick={onOpenDetailedGuide}
              className="font-medium uppercase tracking-[0.12em] text-[#111111] underline"
            >
              Enter Measurements
            </button>
          )}
        </div>
      )}

      {result && (
        <div
          className="mt-3 space-y-2 border-t border-[#EAE8E2] pt-3 text-xs"
          data-testid="pdp-fit-result"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="text-[#888780]">Recommended: </span>
              <span className="font-semibold text-[#111111]">
                {result.recommended_size ?? "See Size Chart"}
              </span>
              <span className="ml-2 text-[10px] uppercase tracking-[0.12em] text-[#888780]">
                ({result.fit_confidence})
              </span>
            </div>
            {result.recommended_size && onSelectRecommendedSize && (
              <button
                type="button"
                onClick={() =>
                  onSelectRecommendedSize(result.recommended_size as string)
                }
                data-testid="pdp-apply-recommended-size"
                className="border border-[#111111] px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.14em] text-[#111111] hover:bg-[#111111] hover:text-[#F7F6F3]"
              >
                Select {result.recommended_size}
              </button>
            )}
          </div>

          <p className="leading-relaxed text-[#252522]">{result.explanation}</p>

          {result.alternative_size && (
            <p className="text-[#888780]">
              Alternative size: {result.alternative_size}
            </p>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-[#888780]">
            <span>
              Profile:{" "}
              {result.measurement_profile_status === "ACTIVE_CONSENTED"
                ? "Active Encrypted Profile"
                : result.measurement_profile_status === "CONSENT_REQUIRED"
                  ? "Consent Required"
                  : "No Saved Profile"}
            </span>
            <div className="flex items-center gap-3">
              {result.measurement_profile_status !== "ACTIVE_CONSENTED" && (
                <Link
                  href="/account/measurements"
                  className="underline hover:text-[#111111]"
                >
                  Manage Measurements
                </Link>
              )}
              {result.custom_fit_eligible && (
                <Link
                  href={`/form/${productSlug}`}
                  className="font-medium text-[#792F36] underline"
                >
                  Configure Custom Fit
                </Link>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
