"use client";

import React, { useCallback, useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type {
  CustomerConsent,
  MeasurementProfile,
  PersonalisationProfile,
} from "@/types/commerce";

const STYLE_OPTIONS = ["Architectural", "Minimalist", "Tailored", "Relaxed", "Utilitarian"];
const FIT_OPTIONS = ["Slim", "Tailored", "Relaxed", "Boxy"];
const COLOR_OPTIONS = ["Charcoal", "Black", "Warm White", "Stone", "Oxblood", "Muted Grey"];
const MATERIAL_OPTIONS = ["Cotton Poplin", "Merino Wool", "Linen", "Selvedge Denim", "Leather"];
const OCCASION_OPTIONS = ["Work", "Travel", "Casual", "Social", "Formal"];
const CONSENT_ITEMS: Array<{ type: string; label: string; desc: string }> = [
  {
    type: "PERSONALISATION",
    label: "Explicit Style & Size Personalisation",
    desc: "Allows AUREN to rank recommendations using your saved style, colour, material, and size profile.",
  },
  {
    type: "BEHAVIOURAL_PERSONALISATION",
    label: "Behavioural Learning",
    desc: "Allows AUREN to learn from your browsing, wishlist, and purchase signals.",
  },
  {
    type: "MEASUREMENT_STORAGE",
    label: "Encrypted Body Measurements (AES-256-GCM)",
    desc: "Required to store and decrypt your body measurements for Fit Intelligence and 3D Try-On.",
  },
  {
    type: "CAMERA_PROPORTION_CAPTURE",
    label: "Camera Proportion Capture",
    desc: "Opt-in for client-side camera proportion estimation (estimates require your confirmation before saving).",
  },
  {
    type: "WARDROBE_STORAGE",
    label: "Digital Wardrobe Storage",
    desc: "Allows storing private garment photographs and wardrobe outfits.",
  },
  {
    type: "CARE_REMINDERS",
    label: "Post-Purchase Care Reminders",
    desc: "Allows scheduling garment maintenance reminders.",
  },
];

function toggleTag(list: string[], value: string): string[] {
  return list.includes(value)
    ? list.filter((item) => item !== value)
    : [...list, value];
}

export function ProfileIntelligenceDashboard() {
  const [profile, setProfile] = useState<PersonalisationProfile | null>(null);
  const [consents, setConsents] = useState<CustomerConsent[]>([]);
  const [measurements, setMeasurements] = useState<MeasurementProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Editable profile state
  const [units, setUnits] = useState<"cm" | "in">("cm");
  const [styles, setStyles] = useState<string[]>([]);
  const [fits, setFits] = useState<string[]>([]);
  const [prefColors, setPrefColors] = useState<string[]>([]);
  const [exclColors, setExclColors] = useState<string[]>([]);
  const [materials, setMaterials] = useState<string[]>([]);
  const [occasions, setOccasions] = useState<string[]>([]);
  const [complexion, setComplexion] = useState("");
  const [contrast, setContrast] = useState("");
  const [budgetMin, setBudgetMin] = useState("");
  const [budgetMax, setBudgetMax] = useState("");
  const [shirtSize, setShirtSize] = useState("");
  const [trouserSize, setTrouserSize] = useState("");
  const [shoeSize, setShoeSize] = useState("");

  // Quick body measurement editor
  const [heightCm, setHeightCm] = useState("178");
  const [chestCm, setChestCm] = useState("98");
  const [waistCm, setWaistCm] = useState("82");
  const [shoulderCm, setShoulderCm] = useState("45");

  const applyLoadedData = useCallback(
    (
      pref: PersonalisationProfile,
      cons: CustomerConsent[],
      meas: MeasurementProfile[]
    ) => {
      setProfile(pref);
      setConsents(cons);
      setMeasurements(meas);

      setUnits(pref.preferred_units === "in" ? "in" : "cm");
      setStyles(pref.preferred_styles || []);
      setFits(pref.preferred_fits || []);
      setPrefColors(pref.preferred_colors || []);
      setExclColors(pref.excluded_colors || []);
      setMaterials(pref.preferred_materials || []);
      setOccasions(pref.preferred_occasions || []);
      setComplexion(pref.appearance_preferences?.complexion || "");
      setContrast(pref.appearance_preferences?.contrast || "");
      setBudgetMin(
        pref.budget_min_paise ? String(Math.round(pref.budget_min_paise / 100)) : ""
      );
      setBudgetMax(
        pref.budget_max_paise ? String(Math.round(pref.budget_max_paise / 100)) : ""
      );
      setShirtSize(pref.preferred_sizes?.shirts || "");
      setTrouserSize(pref.preferred_sizes?.trousers || "");
      setShoeSize(pref.preferred_sizes?.footwear || "");

      if (meas.length > 0) {
        const m = meas[0].measurements;
        if (m.height_cm) setHeightCm(String(m.height_cm));
        if (m.chest_cm) setChestCm(String(m.chest_cm));
        if (m.waist_cm) setWaistCm(String(m.waist_cm));
        if (m.shoulder_cm) setShoulderCm(String(m.shoulder_cm));
      }
    },
    []
  );

  const loadAll = useCallback(async () => {
    setError(null);
    try {
      const [pref, cons, meas] = await Promise.all([
        commerceApi.getPersonalisationProfile(),
        commerceApi.getConsents().catch(() => [] as CustomerConsent[]),
        commerceApi.getMeasurements().catch(() => [] as MeasurementProfile[]),
      ]);
      applyLoadedData(pref, cons, meas);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load profile intelligence.");
    } finally {
      setLoading(false);
    }
  }, [applyLoadedData]);

  useEffect(() => {
    let active = true;
    Promise.all([
      commerceApi.getPersonalisationProfile(),
      commerceApi.getConsents().catch(() => [] as CustomerConsent[]),
      commerceApi.getMeasurements().catch(() => [] as MeasurementProfile[]),
    ])
      .then(([pref, cons, meas]) => {
        if (!active) return;
        applyLoadedData(pref, cons, meas);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Unable to load profile intelligence.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [applyLoadedData]);

  async function handleSavePreferences(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setStatusMsg(null);
    setError(null);
    try {
      const updated = await commerceApi.updatePersonalisationProfile({
        preferred_units: units,
        preferred_styles: styles,
        preferred_fits: fits,
        preferred_colors: prefColors,
        excluded_colors: exclColors,
        preferred_materials: materials,
        preferred_occasions: occasions,
        appearance_preferences: {
          ...(complexion ? { complexion } : {}),
          ...(contrast ? { contrast } : {}),
        },
        preferred_sizes: {
          ...(shirtSize ? { shirts: shirtSize } : {}),
          ...(trouserSize ? { trousers: trouserSize } : {}),
          ...(shoeSize ? { footwear: shoeSize } : {}),
        },
        budget_min_paise: budgetMin ? Math.max(0, Math.round(Number(budgetMin) * 100)) : null,
        budget_max_paise: budgetMax ? Math.max(0, Math.round(Number(budgetMax) * 100)) : null,
      });
      setProfile(updated);
      setStatusMsg("Profile intelligence preferences saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save preferences.");
    } finally {
      setSaving(false);
    }
  }

  async function handleConsentToggle(type: string, granted: boolean) {
    setError(null);
    setStatusMsg(null);
    try {
      if (type === "PERSONALISATION") {
        await commerceApi.updatePersonalisationConsent({ personalisation_consent: granted });
      } else if (type === "BEHAVIOURAL_PERSONALISATION") {
        await commerceApi.updatePersonalisationConsent({ behavioural_consent: granted });
      } else {
        await commerceApi.updateConsent({ consent_type: type, granted });
      }
      await loadAll();
      setStatusMsg(`Updated ${type.replace(/_/g, " ").toLowerCase()} consent.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update consent.");
    }
  }

  async function handleSaveBodyProfile(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setStatusMsg(null);
    try {
      const payloadMeasurements = {
        height_cm: Number(heightCm),
        chest_cm: Number(chestCm),
        waist_cm: Number(waistCm),
        shoulder_cm: Number(shoulderCm),
      };
      if (measurements.length > 0) {
        await commerceApi.updateMeasurement(measurements[0].id, {
          measurements: payloadMeasurements,
          source: "CUSTOMER_CONFIRMED",
          units,
        });
      } else {
        await commerceApi.createMeasurement({
          profile_label: "Primary Body Profile",
          measurements: payloadMeasurements,
          source: "CUSTOMER_CONFIRMED",
          units,
        });
      }
      await loadAll();
      setStatusMsg("Validated body profile saved (AES-256-GCM encrypted).");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Ensure MEASUREMENT_STORAGE consent is enabled before saving."
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleDeleteBodyProfile(id: string) {
    setError(null);
    try {
      await commerceApi.deleteMeasurement(id);
      await loadAll();
      setStatusMsg("Measurement profile deleted.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete measurement profile.");
    }
  }

  async function handleResetProfile() {
    setError(null);
    setStatusMsg(null);
    try {
      const reset = await commerceApi.resetPersonalisationProfile();
      setProfile(reset);
      await loadAll();
      setStatusMsg("Personalisation preferences reset.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to reset preferences.");
    }
  }

  if (loading) {
    return (
      <div className="mt-12 border-t border-[#EAE8E2] pt-10">
        <div className="h-24 w-full animate-pulse bg-[#EAE8E2]" />
      </div>
    );
  }

  const consentMap = new Map(consents.map((c) => [c.consent_type, c.granted]));
  const activeMeas = measurements[0] ?? null;

  return (
    <section
      data-testid="profile-intelligence-dashboard"
      className="mt-14 space-y-10 border-t border-[#EAE8E2] pt-10"
    >
      {/* Intelligence Overview Header */}
      <div className="flex flex-col gap-4 border border-[#EAE8E2] bg-[#EAE8E2]/30 p-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            AUREN Personal Intelligence
          </p>
          <h2 className="mt-1 text-xl font-medium text-[#111111]">
            Profile as Source of Truth
          </h2>
          <p className="mt-1 text-xs text-[#252522]">
            Inspect, edit, and control every attribute used by Fit Intelligence, Personal Stylist, and Recommendations.
          </p>
        </div>
        <div className="grid grid-cols-3 gap-4 text-center text-xs">
          <div className="border border-[#EAE8E2] bg-[#F7F6F3] px-3 py-2">
            <p className="text-lg font-medium text-[#111111]" data-testid="profile-completeness">
              {profile?.completeness_percent ?? 0}%
            </p>
            <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
              Completeness
            </p>
          </div>
          <div className="border border-[#EAE8E2] bg-[#F7F6F3] px-3 py-2">
            <p className="text-lg font-medium text-[#111111]">
              {profile?.confirmed_count ?? 0}
            </p>
            <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
              Confirmed
            </p>
          </div>
          <div className="border border-[#EAE8E2] bg-[#F7F6F3] px-3 py-2">
            <p className="text-lg font-medium text-[#111111]">
              {activeMeas?.is_validated ? "Valid" : activeMeas ? "Draft" : "Unset"}
            </p>
            <p className="text-[10px] uppercase tracking-[0.14em] text-[#888780]">
              Body Profile
            </p>
          </div>
        </div>
      </div>

      {statusMsg ? (
        <p role="status" className="border border-[#252522]/20 bg-[#EAE8E2]/40 px-4 py-2.5 text-xs text-[#111111]">
          {statusMsg}
        </p>
      ) : null}
      {error ? (
        <p role="alert" className="border border-[#792F36]/40 bg-[#792F36]/10 px-4 py-2.5 text-xs text-[#792F36]">
          {error}
        </p>
      ) : null}

      {/* Body Profile & Measurements */}
      <form onSubmit={handleSaveBodyProfile} className="space-y-4 border border-[#EAE8E2] p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
              Body Profile &amp; Measurements
            </h3>
            <p className="mt-1 text-xs text-[#888780]">
              {activeMeas
                ? `Source: ${activeMeas.source ?? "CUSTOMER_CONFIRMED"} · Confidence: ${Math.round((activeMeas.confidence ?? 1) * 100)}%`
                : "Enter measurements in cm (requires MEASUREMENT_STORAGE consent)."}
            </p>
          </div>
          {activeMeas ? (
            <button
              type="button"
              onClick={() => void handleDeleteBodyProfile(activeMeas.id)}
              className="border border-[#792F36]/40 px-3 py-1.5 text-[10px] uppercase tracking-[0.14em] text-[#792F36]"
            >
              Delete Body Profile
            </button>
          ) : null}
        </div>
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <label className="text-xs text-[#888780]">
            Height (cm)
            <input
              type="number"
              step="0.5"
              value={heightCm}
              onChange={(e) => setHeightCm(e.target.value)}
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Chest (cm)
            <input
              type="number"
              step="0.5"
              value={chestCm}
              onChange={(e) => setChestCm(e.target.value)}
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Waist (cm)
            <input
              type="number"
              step="0.5"
              value={waistCm}
              onChange={(e) => setWaistCm(e.target.value)}
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Shoulder (cm)
            <input
              type="number"
              step="0.5"
              value={shoulderCm}
              onChange={(e) => setShoulderCm(e.target.value)}
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111]"
            />
          </label>
        </div>
        <button
          type="submit"
          disabled={saving}
          data-testid="save-body-profile-btn"
          className="border border-[#111111] bg-[#111111] px-5 py-2 text-xs font-medium uppercase tracking-[0.14em] text-[#F7F6F3]"
        >
          Confirm &amp; Save Measurements
        </button>
      </form>

      {/* Style, Colour, Appearance, Shopping, Sizes & Lifestyle */}
      <form onSubmit={handleSavePreferences} className="space-y-6 border border-[#EAE8E2] p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
            Style, Appearance, Sizing &amp; Lifestyle Preferences
          </h3>
          <button
            type="button"
            onClick={() => void handleResetProfile()}
            data-testid="reset-profile-prefs-btn"
            className="text-[11px] uppercase tracking-[0.14em] text-[#792F36] underline underline-offset-4"
          >
            Reset Preferences
          </button>
        </div>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <div>
            <p className="text-xs font-medium text-[#111111]">Preferred Styles</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {STYLE_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setStyles((prev) => toggleTag(prev, opt))}
                  className={`border px-3 py-1.5 text-xs ${
                    styles.includes(opt)
                      ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                      : "border-[#252522]/25 text-[#252522]"
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          <div>
            <p className="text-xs font-medium text-[#111111]">Preferred Fits</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {FIT_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setFits((prev) => toggleTag(prev, opt))}
                  className={`border px-3 py-1.5 text-xs ${
                    fits.includes(opt)
                      ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                      : "border-[#252522]/25 text-[#252522]"
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          <div>
            <p className="text-xs font-medium text-[#111111]">Preferred Colours</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {COLOR_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setPrefColors((prev) => toggleTag(prev, opt))}
                  className={`border px-3 py-1.5 text-xs ${
                    prefColors.includes(opt)
                      ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                      : "border-[#252522]/25 text-[#252522]"
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          <div>
            <p className="text-xs font-medium text-[#111111]">Excluded Colours</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {COLOR_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setExclColors((prev) => toggleTag(prev, opt))}
                  className={`border px-3 py-1.5 text-xs ${
                    exclColors.includes(opt)
                      ? "border-[#792F36] bg-[#792F36] text-[#F7F6F3]"
                      : "border-[#252522]/25 text-[#252522]"
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          <div>
            <p className="text-xs font-medium text-[#111111]">Preferred Materials</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {MATERIAL_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setMaterials((prev) => toggleTag(prev, opt))}
                  className={`border px-3 py-1.5 text-xs ${
                    materials.includes(opt)
                      ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                      : "border-[#252522]/25 text-[#252522]"
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          <div>
            <p className="text-xs font-medium text-[#111111]">Lifestyle &amp; Occasions</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {OCCASION_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setOccasions((prev) => toggleTag(prev, opt))}
                  className={`border px-3 py-1.5 text-xs ${
                    occasions.includes(opt)
                      ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                      : "border-[#252522]/25 text-[#252522]"
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Units, Appearance, Budget & Sizes */}
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <label className="text-xs text-[#888780]">
            Preferred Units
            <select
              value={units}
              onChange={(e) => setUnits(e.target.value === "in" ? "in" : "cm")}
              className="mt-1 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs text-[#111111]"
            >
              <option value="cm">Centimetres (cm)</option>
              <option value="in">Inches (in)</option>
            </select>
          </label>
          <label className="text-xs text-[#888780]">
            Min Budget (INR)
            <input
              type="number"
              value={budgetMin}
              onChange={(e) => setBudgetMin(e.target.value)}
              placeholder="e.g. 2500"
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Max Budget (INR)
            <input
              type="number"
              value={budgetMax}
              onChange={(e) => setBudgetMax(e.target.value)}
              placeholder="e.g. 15000"
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Complexion / Palette (Optional)
            <input
              type="text"
              value={complexion}
              onChange={(e) => setComplexion(e.target.value)}
              placeholder="e.g. Warm Olive"
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Shirt Size
            <input
              type="text"
              value={shirtSize}
              onChange={(e) => setShirtSize(e.target.value)}
              placeholder="e.g. L"
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Trouser Size
            <input
              type="text"
              value={trouserSize}
              onChange={(e) => setTrouserSize(e.target.value)}
              placeholder="e.g. 32"
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Footwear Size
            <input
              type="text"
              value={shoeSize}
              onChange={(e) => setShoeSize(e.target.value)}
              placeholder="e.g. UK 9"
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            />
          </label>
          <label className="text-xs text-[#888780]">
            Contrast Preference
            <input
              type="text"
              value={contrast}
              onChange={(e) => setContrast(e.target.value)}
              placeholder="e.g. Tonal / High"
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            />
          </label>
        </div>

        <button
          type="submit"
          disabled={saving}
          data-testid="save-profile-prefs-btn"
          className="border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-[#F7F6F3]"
        >
          Save Profile Preferences
        </button>
      </form>

      {/* Personalisation & Privacy Controls */}
      <div className="space-y-4 border border-[#EAE8E2] p-6">
        <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
          Personalisation &amp; Privacy Controls
        </h3>
        <div className="divide-y divide-[#EAE8E2]">
          {CONSENT_ITEMS.map((item) => {
            const granted =
              item.type === "PERSONALISATION"
                ? Boolean(profile?.personalisation_consent)
                : item.type === "BEHAVIOURAL_PERSONALISATION"
                  ? Boolean(profile?.behavioural_consent)
                  : Boolean(consentMap.get(item.type));
            return (
              <div
                key={item.type}
                className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <p className="text-xs font-medium text-[#111111]">{item.label}</p>
                  <p className="text-[11px] text-[#888780]">{item.desc}</p>
                </div>
                <button
                  type="button"
                  data-testid={`consent-toggle-${item.type}`}
                  aria-pressed={granted}
                  onClick={() => void handleConsentToggle(item.type, !granted)}
                  className={`shrink-0 border px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] ${
                    granted
                      ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                      : "border-[#252522]/25 text-[#252522]"
                  }`}
                >
                  {granted ? "Enabled" : "Disabled"}
                </button>
              </div>
            );
          })}
        </div>
      </div>

      {/* Attribute Provenance & Explainability */}
      {profile?.attribute_provenance ? (
        <div className="space-y-3 border border-[#EAE8E2] p-6">
          <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
            Attribute Provenance &amp; How AUREN Uses Your Data
          </h3>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {Object.entries(profile.attribute_provenance).map(([key, meta]) => (
              <div key={key} className="border border-[#EAE8E2] p-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium uppercase tracking-[0.12em] text-[#111111]">
                    {key.replace(/_/g, " ")}
                  </span>
                  <span className="text-[10px] uppercase tracking-[0.12em] text-[#888780]">
                    {meta.is_validated ? meta.source : "UNSET"}
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-[#888780]">
                  {meta.impact_explanation}
                </p>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  );
}
