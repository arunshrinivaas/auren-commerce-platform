"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type { Customer, PersonalisationProfile } from "@/types/commerce";

export function PersonalisationPreferencesManager() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [profile, setProfile] = useState<PersonalisationProfile | null>(null);

  const [categories, setCategories] = useState("");
  const [colors, setColors] = useState("");
  const [styles, setStyles] = useState("");
  const [occasions, setOccasions] = useState("");
  const [excludedCategories, setExcludedCategories] = useState("");
  const [budgetMaxInr, setBudgetMaxInr] = useState("");

  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function syncFields(p: PersonalisationProfile) {
    setProfile(p);
    setCategories(p.preferred_categories.join(", "));
    setColors(p.preferred_colors.join(", "));
    setStyles(p.preferred_styles.join(", "));
    setOccasions(p.preferred_occasions.join(", "));
    setExcludedCategories(p.excluded_categories.join(", "));
    setBudgetMaxInr(
      p.budget_max_paise ? String(Math.round(p.budget_max_paise / 100)) : ""
    );
  }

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
        const p = await commerceApi.getPersonalisationProfile();
        if (!cancelled) syncFields(p);
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Unable to load preferences."
          );
        }
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  function splitCsv(v: string): string[] {
    return v
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setStatusMessage(null);
    try {
      const budgetPaise = budgetMaxInr.trim()
        ? Math.round(Number(budgetMaxInr.trim()) * 100)
        : null;
      const updated = await commerceApi.updatePersonalisationProfile({
        preferred_categories: splitCsv(categories),
        preferred_colors: splitCsv(colors),
        preferred_styles: splitCsv(styles),
        preferred_occasions: splitCsv(occasions),
        excluded_categories: splitCsv(excludedCategories),
        budget_max_paise: Number.isFinite(budgetPaise as number)
          ? budgetPaise
          : null,
      });
      syncFields(updated);
      setStatusMessage("Style preferences saved.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not save preferences."
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleConsentChange(
    field: "personalisation_consent" | "behavioural_consent",
    val: boolean
  ) {
    setError(null);
    setStatusMessage(null);
    const prevProfile = profile;
    setProfile((prev) => (prev ? { ...prev, [field]: val } : prev));
    try {
      const updated = await commerceApi.updatePersonalisationConsent({
        [field]: val,
      });
      setProfile(updated);
      setStatusMessage("Privacy consent updated.");
    } catch (err) {
      setProfile(prevProfile);
      setError(err instanceof Error ? err.message : "Could not update consent.");
    }
  }

  async function handleReset() {
    setError(null);
    setStatusMessage(null);
    try {
      const reset = await commerceApi.resetPersonalisationProfile();
      syncFields(reset);
      setStatusMessage(
        "Preferences reset and behavioural interaction history deleted."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reset profile.");
    }
  }

  if (!authChecked) {
    return (
      <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10">
        <p className="text-xs uppercase tracking-[0.2em] text-[#5A5852]">
          Loading Preferences…
        </p>
      </div>
    );
  }

  if (!customer) {
    return (
      <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10">
        <div className="max-w-xl border border-[#EAE8E2] bg-[#F7F6F3] p-8">
          <h1 className="font-serif text-3xl text-[#111111]">
            Style Preferences &amp; Privacy
          </h1>
          <p className="mt-3 text-sm text-[#5A5852]">
            Sign in to manage your explicit style preferences, personalisation
            consents, and browsing history.
          </p>
          <Link
            href="/account"
            className="mt-6 inline-block bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.18em] text-[#F7F6F3]"
          >
            Sign In
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1440px] px-4 py-10 sm:px-6 lg:px-10">
      <div className="border-b border-[#EAE8E2] pb-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-[#792F36]">
          AUREN Account · Personalisation
        </p>
        <h1 className="mt-2 font-serif text-3xl text-[#111111]">
          Style Preferences &amp; Privacy Controls
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-[#5A5852]">
          Explicit preferences are kept strictly separate from inferred
          browsing signals. You may opt out or reset your profile at any time.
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
        <div className="mt-6 border border-[#252522]/30 bg-[#EAE8E2] px-4 py-3 text-sm text-[#111111]">
          {statusMessage}
        </div>
      )}

      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        <section className="space-y-4 border border-[#EAE8E2] bg-[#F7F6F3] p-6 lg:col-span-5">
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
            Consent Controls
          </p>

          <label className="flex items-start gap-3 text-xs text-[#252522]">
            <input
              type="checkbox"
              checked={Boolean(profile?.personalisation_consent)}
              onChange={(e) =>
                void handleConsentChange(
                  "personalisation_consent",
                  e.target.checked
                )
              }
              data-testid="consent-personalisation"
              className="mt-0.5"
            />
            <span>
              <strong>Personalised Recommendations (PERSONALISATION):</strong>{" "}
              Use my explicit style preferences, saved items, and purchases to
              rank AUREN recommendations.
            </span>
          </label>

          <label className="flex items-start gap-3 text-xs text-[#252522]">
            <input
              type="checkbox"
              checked={Boolean(profile?.behavioural_consent)}
              onChange={(e) =>
                void handleConsentChange(
                  "behavioural_consent",
                  e.target.checked
                )
              }
              data-testid="consent-behavioural"
              className="mt-0.5"
            />
            <span>
              <strong>
                Behavioural Signals (BEHAVIOURAL_PERSONALISATION):
              </strong>{" "}
              Include recent product views and searches (90-day retention).
            </span>
          </label>

          <div className="border-t border-[#EAE8E2] pt-4">
            <button
              type="button"
              onClick={() => void handleReset()}
              data-testid="reset-personalisation-btn"
              className="border border-[#792F36] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#792F36] hover:bg-[#792F36] hover:text-white"
            >
              Reset Profile &amp; Clear Behavioural History
            </button>
          </div>
        </section>

        <section className="border border-[#EAE8E2] bg-[#F7F6F3] p-6 lg:col-span-7">
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#5A5852]">
            Explicit Preferences
          </p>
          <form onSubmit={handleSave} className="mt-4 space-y-4 text-xs">
            <div>
              <label className="block font-medium text-[#111111]">
                Preferred Categories (comma-separated, e.g. knitwear, shirts)
              </label>
              <input
                type="text"
                value={categories}
                onChange={(e) => setCategories(e.target.value)}
                data-testid="pref-categories-input"
                className="mt-1 w-full border border-[#EAE8E2] bg-white px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block font-medium text-[#111111]">
                Preferred Colours (e.g. Charcoal, Stone)
              </label>
              <input
                type="text"
                value={colors}
                onChange={(e) => setColors(e.target.value)}
                data-testid="pref-colors-input"
                className="mt-1 w-full border border-[#EAE8E2] bg-white px-3 py-2 text-sm"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block font-medium text-[#111111]">
                  Style Direction (e.g. minimal, tailored)
                </label>
                <input
                  type="text"
                  value={styles}
                  onChange={(e) => setStyles(e.target.value)}
                  className="mt-1 w-full border border-[#EAE8E2] bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-medium text-[#111111]">
                  Preferred Occasions
                </label>
                <input
                  type="text"
                  value={occasions}
                  onChange={(e) => setOccasions(e.target.value)}
                  className="mt-1 w-full border border-[#EAE8E2] bg-white px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block font-medium text-[#111111]">
                  Excluded Categories
                </label>
                <input
                  type="text"
                  value={excludedCategories}
                  onChange={(e) => setExcludedCategories(e.target.value)}
                  className="mt-1 w-full border border-[#EAE8E2] bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-medium text-[#111111]">
                  Maximum Budget (INR)
                </label>
                <input
                  type="number"
                  min={0}
                  value={budgetMaxInr}
                  onChange={(e) => setBudgetMaxInr(e.target.value)}
                  data-testid="pref-budget-input"
                  className="mt-1 w-full border border-[#EAE8E2] bg-white px-3 py-2 text-sm"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={saving}
              data-testid="save-preferences-btn"
              className="bg-[#111111] px-6 py-2.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] hover:bg-[#792F36] disabled:opacity-50"
            >
              {saving ? "Saving…" : "Save Preferences"}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
