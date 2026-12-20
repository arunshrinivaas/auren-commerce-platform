"use client";

import Link from "next/link";
import React, { useEffect, useMemo, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type {
  CustomFitEligibility,
  Customer,
  FitIntelligenceRecommendResult,
  FitProfileStatus,
  ProductListItem,
  SavedCustomConfig,
} from "@/types/commerce";

function formatInr(paise: number): string {
  return `₹${(paise / 100).toLocaleString("en-IN")}`;
}

export function FitIntelligenceWorkspace() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState(false);

  const [profileStatus, setProfileStatus] = useState<FitProfileStatus | null>(
    null
  );
  const [products, setProducts] = useState<ProductListItem[]>([]);
  const [selectedSlug, setSelectedSlug] = useState<string>("");
  const [fitPreference, setFitPreference] = useState<
    "SLIM" | "REGULAR" | "RELAXED"
  >("REGULAR");

  const [recommendation, setRecommendation] =
    useState<FitIntelligenceRecommendResult | null>(null);
  const [eligibility, setEligibility] = useState<CustomFitEligibility | null>(
    null
  );
  const [savedConfigs, setSavedConfigs] = useState<SavedCustomConfig[]>([]);

  const [loading, setLoading] = useState(false);
  const [savingConfig, setSavingConfig] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const selectedProduct = useMemo(
    () => products.find((p) => p.slug === selectedSlug) ?? null,
    [products, selectedSlug]
  );

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const me = await commerceApi.getMe();
        if (cancelled) return;
        setCustomer(me);
        setAuthChecked(true);
      } catch {
        if (cancelled) return;
        setCustomer(null);
        setAuthChecked(true);
        return;
      }

      try {
        const [statusRes, productsRes, configsRes] = await Promise.all([
          commerceApi.getFitProfileStatus(),
          commerceApi.getProducts(new URLSearchParams({ limit: "30" })),
          commerceApi.getSavedCustomConfigs(),
        ]);
        if (cancelled) return;
        setProfileStatus(statusRes);
        setProducts(productsRes.items);
        if (productsRes.items.length > 0) {
          setSelectedSlug((prev) => prev || productsRes.items[0].slug);
        }
        setSavedConfigs(configsRes);
      } catch (err) {
        if (cancelled) return;
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load Fit Intelligence workspace."
        );
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleRecommend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProduct) return;
    setLoading(true);
    setError(null);
    setStatusMessage(null);
    try {
      const [rec, elig] = await Promise.all([
        commerceApi.fitIntelligenceRecommend({
          product_slug: selectedProduct.slug,
          fit_preference: fitPreference,
          use_saved_profile: true,
        }),
        commerceApi.getCustomFitEligibility(selectedProduct.id),
      ]);
      setRecommendation(rec);
      setEligibility(elig);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to compute fit guidance."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleSaveDefaultCustomConfig = async () => {
    if (!eligibility || !eligibility.custom_fit_eligible || !eligibility.form_options)
      return;
    const patterns =
      (eligibility.form_options.base_patterns as Array<{ id: string }> | undefined) ??
      [];
    const fabrics =
      (eligibility.form_options.fabrics as Array<{ id: string }> | undefined) ?? [];
    if (patterns.length === 0 || fabrics.length === 0) {
      setError("No base pattern or fabric options available for this garment.");
      return;
    }

    setSavingConfig(true);
    setError(null);
    setStatusMessage(null);
    try {
      const created = await commerceApi.createSavedCustomConfig({
        product_slug: eligibility.product_slug,
        base_pattern_id: patterns[0].id,
        fabric_id: fabrics[0].id,
        fit_preference: fitPreference,
        confirm_configuration: false,
      });
      setSavedConfigs((prev) => [created, ...prev]);
      setStatusMessage(
        `Saved custom-fit draft for ${created.product_name} (${formatInr(
          created.computed_unit_price_paise
        )}).`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not save custom configuration."
      );
    } finally {
      setSavingConfig(false);
    }
  };

  const handleDeleteConfig = async (configId: string) => {
    setError(null);
    setStatusMessage(null);
    try {
      await commerceApi.deleteSavedCustomConfig(configId);
      setSavedConfigs((prev) => prev.filter((c) => c.id !== configId));
      setStatusMessage("Saved configuration removed.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not delete configuration."
      );
    }
  };

  if (!authChecked) {
    return (
      <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10">
        <p className="text-xs uppercase tracking-[0.2em] text-[#5A5852]">
          Loading Fit Intelligence…
        </p>
      </div>
    );
  }

  if (!customer) {
    return (
      <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10">
        <div className="max-w-xl border border-[#DDD6C8] bg-[#F8F6F1] p-8">
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#792F36]">
            AUREN Fit Intelligence
          </p>
          <h1 className="mt-2 font-serif text-3xl text-[#111111]">
            Personalised Sizing &amp; Custom Fit
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-[#5A5852]">
            Sign in to access your encrypted measurement profile, personalised
            size recommendations, and Premium Custom Fit configurations.
          </p>
          <Link
            href="/account/login?redirect=/intelligence/fit"
            className="mt-6 inline-block bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.18em] text-[#F8F6F1] hover:bg-[#792F36]"
          >
            Sign In to Continue
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1440px] px-4 py-10 sm:px-6 lg:px-10">
      <div className="border-b border-[#DDD6C8] pb-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#792F36]">
          AUREN Intelligence · Milestone 13.4
        </p>
        <h1 className="mt-2 font-serif text-3xl text-[#111111] sm:text-4xl">
          Fit Intelligence &amp; Premium Custom Fit
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#5A5852]">
          Deterministic size recommendations powered by your AES-256-GCM
          encrypted measurement profile and integrated with AUREN Form custom
          tailoring. Raw measurements are never exposed to AI models or logs.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="mt-6 border border-[#792F36]/40 bg-[#792F36]/5 px-4 py-3 text-sm text-[#792F36]"
        >
          {error}
        </div>
      )}

      {statusMessage && (
        <div className="mt-6 border border-[#252522]/30 bg-[#EBE6DC] px-4 py-3 text-sm text-[#111111]">
          {statusMessage}
        </div>
      )}

      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        {/* Left column: Profile Status + Configurator Controls */}
        <div className="space-y-6 lg:col-span-5">
          <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
                  Encrypted Measurement Profile
                </p>
                <h2 className="mt-1 font-serif text-xl text-[#111111]">
                  {profileStatus?.status === "ACTIVE_CONSENTED"
                    ? "Active & Consented"
                    : profileStatus?.status === "CONSENT_REQUIRED"
                    ? "Consent Required"
                    : "No Saved Profile"}
                </h2>
              </div>
              <span className="border border-[#DDD6C8] bg-[#EBE6DC] px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                AES-256-GCM
              </span>
            </div>

            <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-[#DDD6C8] pt-4 text-xs">
              <div>
                <dt className="text-[#5A5852]">Saved Profiles</dt>
                <dd className="mt-0.5 font-medium text-[#111111]">
                  {profileStatus?.profile_count ?? 0}
                </dd>
              </div>
              <div>
                <dt className="text-[#5A5852]">Storage Consent</dt>
                <dd className="mt-0.5 font-medium text-[#111111]">
                  {profileStatus?.measurement_storage_consent
                    ? "Granted"
                    : "Not Granted"}
                </dd>
              </div>
            </dl>

            <div className="mt-5">
              <Link
                href="/account/measurements"
                className="inline-block border border-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#111111] hover:text-[#F8F6F1]"
              >
                Manage Measurements &amp; Consent
              </Link>
            </div>
          </section>

          <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
              Size Recommendation Studio
            </p>
            <form onSubmit={handleRecommend} className="mt-4 space-y-4">
              <div>
                <label
                  htmlFor="fit-product-select"
                  className="block text-xs font-medium uppercase tracking-[0.12em] text-[#111111]"
                >
                  Select Garment
                </label>
                <select
                  id="fit-product-select"
                  value={selectedSlug}
                  onChange={(e) => setSelectedSlug(e.target.value)}
                  className="mt-1.5 w-full border border-[#DDD6C8] bg-white px-3 py-2.5 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                >
                  {products.map((p) => (
                    <option key={p.id} value={p.slug}>
                      {p.name} ({p.category_name})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <span className="block text-xs font-medium uppercase tracking-[0.12em] text-[#111111]">
                  Fit Preference
                </span>
                <div className="mt-1.5 grid grid-cols-3 gap-2">
                  {(["SLIM", "REGULAR", "RELAXED"] as const).map((pref) => (
                    <button
                      key={pref}
                      type="button"
                      onClick={() => setFitPreference(pref)}
                      className={`border px-3 py-2 text-xs font-medium uppercase tracking-[0.12em] transition-colors ${
                        fitPreference === pref
                          ? "border-[#111111] bg-[#111111] text-[#F8F6F1]"
                          : "border-[#DDD6C8] bg-white text-[#111111] hover:border-[#111111]"
                      }`}
                    >
                      {pref}
                    </button>
                  ))}
                </div>
              </div>

              <button
                type="submit"
                disabled={loading || !selectedProduct}
                className="w-full bg-[#111111] px-5 py-3 text-xs font-medium uppercase tracking-[0.18em] text-[#F8F6F1] hover:bg-[#792F36] disabled:opacity-50"
              >
                {loading ? "Analysing Fit…" : "Get Fit Recommendation"}
              </button>
            </form>
          </section>
        </div>

        {/* Right column: Recommendation Result + Custom Fit Eligibility & Saved Configs */}
        <div className="space-y-6 lg:col-span-7">
          <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
              Fit Recommendation
            </p>
            {!recommendation ? (
              <p className="mt-4 text-sm text-[#5A5852]">
                Choose a garment and fit preference to receive your
                deterministic size guidance and custom-fit eligibility.
              </p>
            ) : (
              <div className="mt-4 space-y-4">
                <div className="flex flex-wrap items-baseline justify-between gap-4 border-b border-[#DDD6C8] pb-4">
                  <div>
                    <h2 className="font-serif text-2xl text-[#111111]">
                      {recommendation.product_name}
                    </h2>
                    <p className="text-xs uppercase tracking-[0.12em] text-[#5A5852]">
                      {recommendation.category_name} ·{" "}
                      {recommendation.fit_preference} Fit
                    </p>
                  </div>
                  <div className="text-right">
                    <span className="block text-[10px] uppercase tracking-[0.14em] text-[#5A5852]">
                      Recommended Size
                    </span>
                    <span className="font-serif text-3xl text-[#792F36]">
                      {recommendation.recommended_size ?? "—"}
                    </span>
                  </div>
                </div>

                <div className="grid gap-3 text-xs sm:grid-cols-3">
                  <div className="border border-[#DDD6C8] bg-white p-3">
                    <span className="block text-[#5A5852]">Confidence</span>
                    <span className="mt-0.5 block font-semibold text-[#111111]">
                      {recommendation.fit_confidence}
                    </span>
                  </div>
                  <div className="border border-[#DDD6C8] bg-white p-3">
                    <span className="block text-[#5A5852]">Alternative Size</span>
                    <span className="mt-0.5 block font-semibold text-[#111111]">
                      {recommendation.alternative_size ?? "None"}
                    </span>
                  </div>
                  <div className="border border-[#DDD6C8] bg-white p-3">
                    <span className="block text-[#5A5852]">Stock Status</span>
                    <span className="mt-0.5 block font-semibold text-[#111111]">
                      {recommendation.variant_available
                        ? "In Stock"
                        : "Check Variants"}
                    </span>
                  </div>
                </div>

                <p className="text-sm leading-relaxed text-[#252522]">
                  {recommendation.explanation}
                </p>

                {recommendation.fit_warnings.length > 0 && (
                  <ul className="space-y-1 border-l-2 border-[#792F36] pl-3 text-xs text-[#792F36]">
                    {recommendation.fit_warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                )}

                <div className="flex flex-wrap gap-3 pt-2">
                  <Link
                    href={`/products/${recommendation.product_slug}`}
                    className="border border-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#111111] hover:text-[#F8F6F1]"
                  >
                    View Garment
                  </Link>
                </div>
              </div>
            )}
          </section>

          {eligibility && (
            <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
                    Premium Custom Fit Eligibility
                  </p>
                  <h3 className="mt-1 font-serif text-xl text-[#111111]">
                    {eligibility.custom_fit_eligible
                      ? "Eligible for Custom Tailoring"
                      : "Ready-to-Wear Only"}
                  </h3>
                </div>
                <span className="border border-[#DDD6C8] bg-white px-2.5 py-1 text-[10px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                  {eligibility.fulfillment_mode}
                </span>
              </div>
              <p className="mt-2 text-sm text-[#5A5852]">{eligibility.reason}</p>
              {eligibility.custom_fit_eligible && (
                <div className="mt-4 flex flex-wrap gap-3">
                  <button
                    type="button"
                    onClick={handleSaveDefaultCustomConfig}
                    disabled={savingConfig}
                    className="bg-[#792F36] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#F8F6F1] hover:bg-[#111111] disabled:opacity-50"
                  >
                    {savingConfig ? "Saving…" : "Save Custom Fit Draft"}
                  </button>
                  <Link
                    href={`/form/configure/${eligibility.product_slug}`}
                    className="border border-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#111111] hover:text-[#F8F6F1]"
                  >
                    Open Full Configurator
                  </Link>
                </div>
              )}
            </section>
          )}

          <section className="border border-[#DDD6C8] bg-[#F8F6F1] p-6">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
              Saved Custom Configurations
            </p>
            {savedConfigs.length === 0 ? (
              <p className="mt-3 text-sm text-[#5A5852]">
                No saved custom-fit configurations yet.
              </p>
            ) : (
              <ul className="mt-4 space-y-3">
                {savedConfigs.map((cfg) => (
                  <li
                    key={cfg.id}
                    className="flex flex-wrap items-center justify-between gap-4 border border-[#DDD6C8] bg-white p-4"
                  >
                    <div>
                      <p className="font-serif text-base text-[#111111]">
                        {cfg.product_name}
                      </p>
                      <p className="text-xs text-[#5A5852]">
                        {cfg.status} · {formatInr(cfg.computed_unit_price_paise)}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDeleteConfig(cfg.id)}
                      className="border border-[#DDD6C8] px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#792F36] hover:border-[#792F36]"
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
