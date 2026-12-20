"use client";

import Link from "next/link";
import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AlertCircle, CheckCircle2, Lock, Pencil, ShieldCheck, Trash2 } from "lucide-react";

import { ApiClientError, commerceApi } from "@/lib/api-client";
import { formatShortDate } from "@/lib/format";
import type {
  ConsentAuditEntry,
  Customer,
  CustomerConsent,
  MeasurementProfile,
} from "@/types/commerce";

interface SchemaPreset {
  id: string;
  label: string;
  required: string[];
  optional: string[];
  bounds: Record<string, [number, number]>;
}

const SCHEMA_PRESETS: SchemaPreset[] = [
  {
    id: "form-essentials",
    label: "AUREN Form — Essentials & Base Layer",
    required: ["waist_cm", "hip_cm"],
    optional: ["rise_cm"],
    bounds: {
      waist_cm: [60, 150],
      hip_cm: [70, 160],
      rise_cm: [18, 40],
    },
  },
  {
    id: "form-shirting",
    label: "AUREN Form — Tailored Shirting",
    required: ["chest_cm", "waist_cm"],
    optional: ["shoulder_cm", "sleeve_cm"],
    bounds: {
      chest_cm: [75, 155],
      waist_cm: [60, 150],
      shoulder_cm: [36, 60],
      sleeve_cm: [50, 75],
    },
  },
  {
    id: "form-trousers",
    label: "AUREN Form — Trousers",
    required: ["waist_cm", "hip_cm", "inseam_cm"],
    optional: ["thigh_cm"],
    bounds: {
      waist_cm: [60, 150],
      hip_cm: [70, 160],
      inseam_cm: [60, 100],
      thigh_cm: [40, 85],
    },
  },
];

function formatFieldLabel(key: string): string {
  return key
    .replace(/_cm$/, "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function MeasurementPrivacyManager() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [loading, setLoading] = useState(true);
  const [consents, setConsents] = useState<CustomerConsent[]>([]);
  const [auditHistory, setAuditHistory] = useState<ConsentAuditEntry[]>([]);
  const [profiles, setProfiles] = useState<MeasurementProfile[]>([]);

  // Explicit, non-preselected consent checkboxes
  const [storageCheckbox, setStorageCheckbox] = useState(false);
  const [bespokeCheckbox, setBespokeCheckbox] = useState(false);
  const [confirmRevokeStorage, setConfirmRevokeStorage] = useState(false);
  const [confirmRevokeBespoke, setConfirmRevokeBespoke] = useState(false);
  const [consentBusy, setConsentBusy] = useState<string | null>(null);
  const [consentError, setConsentError] = useState<string | null>(null);
  const [consentStatusMsg, setConsentStatusMsg] = useState<string | null>(null);

  // Measurement form state (in-memory only, never persisted in browser storage)
  const [presetId, setPresetId] = useState<string>(SCHEMA_PRESETS[0].id);
  const [editingProfileId, setEditingProfileId] = useState<string | null>(null);
  const [profileLabel, setProfileLabel] = useState("Primary Fit");
  const [fieldValues, setFieldValues] = useState<Record<string, string>>({});
  const [formBusy, setFormBusy] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [formSuccess, setFormSuccess] = useState<string | null>(null);

  const activePreset = useMemo(
    () => SCHEMA_PRESETS.find((p) => p.id === presetId) ?? SCHEMA_PRESETS[0],
    [presetId]
  );

  const storageConsent = useMemo(
    () => consents.find((c) => c.consent_type === "MEASUREMENT_STORAGE"),
    [consents]
  );
  const bespokeConsent = useMemo(
    () => consents.find((c) => c.consent_type === "BESPOKE_PRODUCTION"),
    [consents]
  );

  const hasStorageConsent = Boolean(storageConsent?.granted);
  const hasBespokeConsent = Boolean(bespokeConsent?.granted);

  const refreshPrivacyData = useCallback(async () => {
    const [cList, history, mList] = await Promise.all([
      commerceApi.getConsents(),
      commerceApi.getConsentHistory(),
      commerceApi.getMeasurements(),
    ]);
    setConsents(cList);
    setAuditHistory(history);
    setProfiles(mList);
  }, []);

  useEffect(() => {
    let active = true;
    commerceApi
      .getMe()
      .then(async (me) => {
        if (!active) return;
        setCustomer(me);
        await refreshPrivacyData();
      })
      .catch(() => {
        if (active) setCustomer(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [refreshPrivacyData]);

  const handleConsentChange = async (
    consentType: "MEASUREMENT_STORAGE" | "BESPOKE_PRODUCTION",
    granted: boolean
  ) => {
    setConsentBusy(consentType);
    setConsentError(null);
    setConsentStatusMsg(null);
    try {
      await commerceApi.updateConsent({
        consent_type: consentType,
        granted,
        policy_version: "2026-01",
      });
      await refreshPrivacyData();
      if (consentType === "MEASUREMENT_STORAGE") {
        setStorageCheckbox(false);
        setConfirmRevokeStorage(false);
      } else {
        setBespokeCheckbox(false);
        setConfirmRevokeBespoke(false);
      }
      setConsentStatusMsg(
        granted
          ? `${consentType} consent granted (Policy v2026-01).`
          : `${consentType} consent revoked and logged in audit history.`
      );
    } catch (err) {
      setConsentError(
        err instanceof Error ? err.message : "Unable to update consent status."
      );
    } finally {
      setConsentBusy(null);
    }
  };

  const startEditing = (profile: MeasurementProfile) => {
    setEditingProfileId(profile.id);
    setProfileLabel(profile.profile_label);
    const nextValues: Record<string, string> = {};
    for (const [k, v] of Object.entries(profile.measurements)) {
      nextValues[k] = String(v);
    }
    setFieldValues(nextValues);
    setFormError(null);
    setFormSuccess(null);
  };

  const resetForm = () => {
    setEditingProfileId(null);
    setProfileLabel("Primary Fit");
    setFieldValues({});
    setFormError(null);
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setFormSuccess(null);

    const parsed: Record<string, number> = {};
    const allFields = Array.from(
      new Set([
        ...activePreset.required,
        ...activePreset.optional,
        ...Object.keys(fieldValues),
      ])
    );

    if (!editingProfileId) {
      for (const reqKey of activePreset.required) {
        const raw = fieldValues[reqKey];
        if (!raw || raw.trim() === "") {
          setFormError(`${formatFieldLabel(reqKey)} (cm) is required.`);
          return;
        }
      }
    }

    for (const key of allFields) {
      const raw = fieldValues[key];
      if (!raw || raw.trim() === "") continue;
      const num = Number(raw);
      if (Number.isNaN(num) || !Number.isFinite(num)) {
        setFormError(`${formatFieldLabel(key)} must be a valid number in centimetres.`);
        return;
      }
      const presetBounds = activePreset.bounds[key];
      const minBound = presetBounds ? presetBounds[0] : 10;
      const maxBound = presetBounds ? presetBounds[1] : 300;
      if (num < minBound || num > maxBound) {
        setFormError(
          `${formatFieldLabel(key)} must be between ${minBound} and ${maxBound} cm.`
        );
        return;
      }
      parsed[key] = num;
    }

    if (Object.keys(parsed).length === 0) {
      setFormError("Enter at least one measurement in centimetres.");
      return;
    }

    setFormBusy(true);
    try {
      if (editingProfileId) {
        const updated = await commerceApi.updateMeasurement(editingProfileId, {
          profile_label: profileLabel.trim() || "Primary Fit",
          measurements: parsed,
        });
        setFormSuccess(
          `Updated "${updated.profile_label}" to version v${updated.measurement_version}.`
        );
      } else {
        const created = await commerceApi.createMeasurement({
          profile_label: profileLabel.trim() || "Primary Fit",
          measurements: parsed,
        });
        setFormSuccess(
          `Saved encrypted profile "${created.profile_label}" (v${created.measurement_version}).`
        );
      }
      resetForm();
      await refreshPrivacyData();
    } catch (err) {
      if (err instanceof ApiClientError) {
        setFormError(err.message);
      } else {
        setFormError(
          err instanceof Error ? err.message : "Unable to save measurement profile."
        );
      }
    } finally {
      setFormBusy(false);
    }
  };

  const handleDeleteProfile = async (profile: MeasurementProfile) => {
    setFormError(null);
    setFormSuccess(null);
    try {
      await commerceApi.deleteMeasurement(profile.id);
      if (editingProfileId === profile.id) {
        resetForm();
      }
      setFormSuccess(`Deleted measurement profile "${profile.profile_label}".`);
      await refreshPrivacyData();
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : "Unable to delete measurement profile."
      );
    }
  };

  if (loading) {
    return (
      <div className="auren-container auren-page-py">
        <p className="text-xs uppercase tracking-[0.16em] text-[#888780]">
          Loading privacy &amp; measurement settings...
        </p>
      </div>
    );
  }

  if (!customer) {
    return (
      <div className="auren-container auren-page-py">
        <div className="max-w-lg border border-[#252522]/20 bg-[#EAE8E2]/35 p-8 space-y-4">
          <div className="flex items-center gap-2 text-[#111111]">
            <Lock className="h-4 w-4" />
            <h1 className="text-lg font-medium">Sign In Required</h1>
          </div>
          <p className="text-xs leading-relaxed text-[#252522]">
            Measurement profiles and privacy consents are protected by customer ownership
            verification and AES-256-GCM encryption. Sign in to manage your measurements.
          </p>
          <Link
            href="/account"
            className="inline-block border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.18em] text-[#F5F3EE]"
          >
            Go to Account Sign In
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="auren-container auren-page-py space-y-12">
      {/* Header & Breadcrumb */}
      <div className="border-b border-[#EAE8E2] pb-6">
        <nav
          aria-label="Breadcrumb"
          className="mb-4 text-[11px] uppercase tracking-[0.16em] text-[#888780]"
        >
          <Link href="/account" className="hover:text-[#111111]">
            Account
          </Link>
          <span className="mx-2">/</span>
          <span className="text-[#111111]">Measurements &amp; Privacy</span>
        </nav>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="auren-h1 font-medium text-[#111111]">
              Measurements &amp; Consent
            </h1>
            <p className="mt-1.5 max-w-2xl text-xs leading-relaxed text-[#888780]">
              Your measurements are encrypted at rest with AES-256-GCM, validated strictly in
              centimetres, and never stored in browser storage or shared with analytics or AI.
            </p>
          </div>
          <Link
            href="/form"
            className="self-start border border-[#252522]/30 px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#111111] hover:border-[#111111]"
          >
            AUREN Form Catalogue
          </Link>
        </div>
      </div>

      {/* Section 1: Explicit Consent Management */}
      <section aria-labelledby="consent-management-heading" className="space-y-6">
        <div>
          <h2
            id="consent-management-heading"
            className="text-xs font-semibold uppercase tracking-[0.18em] text-[#111111]"
          >
            Privacy Consent Controls
          </h2>
          <p className="mt-1 text-xs text-[#888780]">
            Manage reusable storage and production permissions independently.
          </p>
        </div>

        {consentStatusMsg && (
          <div className="flex items-start gap-2 border border-[#252522]/25 bg-[#EAE8E2]/45 p-3 text-xs text-[#111111]">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{consentStatusMsg}</span>
          </div>
        )}
        {consentError && (
          <div className="flex items-start gap-2 border border-[#792F36]/40 bg-[#792F36]/10 p-3 text-xs text-[#792F36]">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{consentError}</span>
          </div>
        )}

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* MEASUREMENT_STORAGE Consent Card */}
          <div className="flex flex-col justify-between border border-[#252522]/20 p-6 space-y-5">
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold uppercase tracking-[0.14em] text-[#111111]">
                  Encrypted Measurement Storage
                </span>
                <span
                  data-testid="consent-status-MEASUREMENT_STORAGE"
                  className={`border px-2 py-0.5 text-[10px] uppercase tracking-[0.16em] ${
                    hasStorageConsent
                      ? "border-[#111111] bg-[#111111] text-[#F5F3EE]"
                      : "border-[#252522]/25 text-[#888780]"
                  }`}
                >
                  {hasStorageConsent ? "Granted" : "Not Granted"}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-[#252522]">
                Allows AUREN to store reusable encrypted measurement profiles for your
                Customised Essentials configurations.
              </p>
              {storageConsent?.policy_version && (
                <p className="text-[11px] text-[#888780]">
                  Policy {storageConsent.policy_version} ·{" "}
                  {hasStorageConsent && storageConsent.granted_at
                    ? `Granted ${formatShortDate(storageConsent.granted_at)}`
                    : storageConsent.revoked_at
                      ? `Revoked ${formatShortDate(storageConsent.revoked_at)}`
                      : "Pending customer decision"}
                </p>
              )}
            </div>

            {hasStorageConsent ? (
              <div className="space-y-3 border-t border-[#EAE8E2] pt-4">
                {!confirmRevokeStorage ? (
                  <button
                    type="button"
                    onClick={() => setConfirmRevokeStorage(true)}
                    className="border border-[#792F36]/50 px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#792F36] hover:bg-[#792F36]/10"
                  >
                    Revoke Storage Consent
                  </button>
                ) : (
                  <div className="space-y-3 border border-[#792F36]/30 bg-[#792F36]/5 p-3 text-xs text-[#252522]">
                    <p className="font-medium text-[#792F36]">
                      Consequence of Revocation:
                    </p>
                    <p>
                      Revoking MEASUREMENT_STORAGE immediately purges all reusable
                      measurement profiles from your account. Existing confirmed orders
                      retain their isolated production snapshots so active craftsmanship is
                      preserved.
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={consentBusy === "MEASUREMENT_STORAGE"}
                        onClick={() =>
                          handleConsentChange("MEASUREMENT_STORAGE", false)
                        }
                        className="border border-[#792F36] bg-[#792F36] px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#F5F3EE] disabled:opacity-40"
                      >
                        Confirm Purge &amp; Revoke
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmRevokeStorage(false)}
                        className="border border-[#252522]/30 px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#252522]"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-3 border-t border-[#EAE8E2] pt-4">
                <label className="flex items-start gap-2.5 text-xs text-[#111111]">
                  <input
                    type="checkbox"
                    checked={storageCheckbox}
                    onChange={(e) => setStorageCheckbox(e.target.checked)}
                    className="mt-0.5 h-4 w-4 accent-[#111111]"
                  />
                  <span>
                    I explicitly consent to AUREN encrypting and storing my reusable
                    measurement profiles (Policy v2026-01).
                  </span>
                </label>
                <button
                  type="button"
                  disabled={!storageCheckbox || consentBusy === "MEASUREMENT_STORAGE"}
                  onClick={() => handleConsentChange("MEASUREMENT_STORAGE", true)}
                  className="border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#F5F3EE] disabled:opacity-40"
                >
                  Grant Storage Consent
                </button>
              </div>
            )}
          </div>

          {/* BESPOKE_PRODUCTION Consent Card */}
          <div className="flex flex-col justify-between border border-[#252522]/20 p-6 space-y-5">
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold uppercase tracking-[0.14em] text-[#111111]">
                  Made-to-Order &amp; Bespoke Production
                </span>
                <span
                  data-testid="consent-status-BESPOKE_PRODUCTION"
                  className={`border px-2 py-0.5 text-[10px] uppercase tracking-[0.16em] ${
                    hasBespokeConsent
                      ? "border-[#111111] bg-[#111111] text-[#F5F3EE]"
                      : "border-[#252522]/25 text-[#888780]"
                  }`}
                >
                  {hasBespokeConsent ? "Granted" : "Not Granted"}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-[#252522]">
                Authorises AUREN patternmakers and atelier craftspeople to use an isolated
                order-specific snapshot of your approved measurements for garment production.
              </p>
              {bespokeConsent?.policy_version && (
                <p className="text-[11px] text-[#888780]">
                  Policy {bespokeConsent.policy_version} ·{" "}
                  {hasBespokeConsent && bespokeConsent.granted_at
                    ? `Granted ${formatShortDate(bespokeConsent.granted_at)}`
                    : bespokeConsent.revoked_at
                      ? `Revoked ${formatShortDate(bespokeConsent.revoked_at)}`
                      : "Pending customer decision"}
                </p>
              )}
            </div>

            {hasBespokeConsent ? (
              <div className="space-y-3 border-t border-[#EAE8E2] pt-4">
                {!confirmRevokeBespoke ? (
                  <button
                    type="button"
                    onClick={() => setConfirmRevokeBespoke(true)}
                    className="border border-[#792F36]/50 px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#792F36] hover:bg-[#792F36]/10"
                  >
                    Revoke Production Consent
                  </button>
                ) : (
                  <div className="space-y-3 border border-[#792F36]/30 bg-[#792F36]/5 p-3 text-xs text-[#252522]">
                    <p className="font-medium text-[#792F36]">
                      Consequence of Revocation:
                    </p>
                    <p>
                      Revoking BESPOKE_PRODUCTION blocks new bespoke production runs and
                      places pre-allocation orders on hold. Orders already in active
                      production retain their required production records without silent
                      corruption.
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={consentBusy === "BESPOKE_PRODUCTION"}
                        onClick={() =>
                          handleConsentChange("BESPOKE_PRODUCTION", false)
                        }
                        className="border border-[#792F36] bg-[#792F36] px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#F5F3EE] disabled:opacity-40"
                      >
                        Confirm Revoke
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmRevokeBespoke(false)}
                        className="border border-[#252522]/30 px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#252522]"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-3 border-t border-[#EAE8E2] pt-4">
                <label className="flex items-start gap-2.5 text-xs text-[#111111]">
                  <input
                    type="checkbox"
                    checked={bespokeCheckbox}
                    onChange={(e) => setBespokeCheckbox(e.target.checked)}
                    className="mt-0.5 h-4 w-4 accent-[#111111]"
                  />
                  <span>
                    I explicitly consent to AUREN creating order-specific encrypted
                    production snapshots for confirmed custom orders (Policy v2026-01).
                  </span>
                </label>
                <button
                  type="button"
                  disabled={!bespokeCheckbox || consentBusy === "BESPOKE_PRODUCTION"}
                  onClick={() => handleConsentChange("BESPOKE_PRODUCTION", true)}
                  className="border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#F5F3EE] disabled:opacity-40"
                >
                  Grant Production Consent
                </button>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Section 2: Measurement Profiles */}
      <section aria-labelledby="measurement-profiles-heading" className="space-y-6">
        <div>
          <h2
            id="measurement-profiles-heading"
            className="text-xs font-semibold uppercase tracking-[0.18em] text-[#111111]"
          >
            Encrypted Measurement Profiles
          </h2>
          <p className="mt-1 text-xs text-[#888780]">
            Create, review, or update reusable profiles in centimetres. Editing a profile
            increments its version for configuration auditability.
          </p>
        </div>

        {!hasStorageConsent ? (
          <div className="flex items-start gap-3 border border-[#252522]/20 bg-[#EAE8E2]/35 p-6 text-xs text-[#252522]">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
            <div>
              <p className="font-medium text-[#111111]">
                Grant Encrypted Measurement Storage consent above to create or view profiles.
              </p>
              <p className="mt-1 text-[#888780]">
                You may still preview Customised Essentials configurations without storing a
                measurement profile.
              </p>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
            {/* Create / Edit Profile Form */}
            <form
              onSubmit={handleSaveProfile}
              className="lg:col-span-5 space-y-5 border border-[#252522]/20 p-6"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                  {editingProfileId ? "Edit Profile" : "New Measurement Profile"}
                </h3>
                {editingProfileId && (
                  <button
                    type="button"
                    onClick={resetForm}
                    className="text-[11px] uppercase tracking-[0.14em] text-[#888780] underline"
                  >
                    Cancel Edit
                  </button>
                )}
              </div>

              <div>
                <label
                  htmlFor="measurement-schema-preset"
                  className="block text-xs text-[#252522]"
                >
                  Garment Measurement Schema
                </label>
                <select
                  id="measurement-schema-preset"
                  value={presetId}
                  onChange={(e) => setPresetId(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
                >
                  {SCHEMA_PRESETS.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="profile-label" className="block text-xs text-[#252522]">
                  Profile Label
                </label>
                <input
                  id="profile-label"
                  type="text"
                  required
                  value={profileLabel}
                  onChange={(e) => setProfileLabel(e.target.value)}
                  className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                {[...activePreset.required, ...activePreset.optional].map((field) => {
                  const isReq = activePreset.required.includes(field);
                  const b = activePreset.bounds[field];
                  return (
                    <div key={field}>
                      <label
                        htmlFor={`field-${field}`}
                        className="block text-xs text-[#252522]"
                      >
                        {formatFieldLabel(field)} {isReq && !editingProfileId ? "*" : "(Opt)"}{" "}
                        <span className="text-[#888780]">
                          ({b[0]}–{b[1]} cm)
                        </span>
                      </label>
                      <input
                        id={`field-${field}`}
                        type="number"
                        step="0.1"
                        value={fieldValues[field] ?? ""}
                        onChange={(e) =>
                          setFieldValues((prev) => ({
                            ...prev,
                            [field]: e.target.value,
                          }))
                        }
                        className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                      />
                    </div>
                  );
                })}
              </div>

              <p className="text-[11px] leading-relaxed text-[#888780]">
                Measurement guidance: measure over light undergarments using a flexible
                tailor&apos;s tape in centimetres (cm), keeping the tape level without pulling
                tight.
              </p>

              {formError && <p className="text-xs text-[#792F36]">{formError}</p>}
              {formSuccess && <p className="text-xs text-[#111111]">{formSuccess}</p>}

              <button
                type="submit"
                disabled={formBusy}
                className="w-full border border-[#111111] bg-[#111111] px-5 py-3 text-xs uppercase tracking-[0.18em] text-[#F5F3EE] disabled:opacity-40"
              >
                {formBusy
                  ? "Encrypting..."
                  : editingProfileId
                    ? "Save New Version"
                    : "Encrypt & Save Profile"}
              </button>
            </form>

            {/* Saved Profiles List */}
            <div className="lg:col-span-7 space-y-4">
              {profiles.length === 0 ? (
                <div className="border border-[#EAE8E2] bg-[#EAE8E2]/20 p-8 text-center text-xs text-[#888780]">
                  No encrypted measurement profiles saved yet.
                </div>
              ) : (
                profiles.map((profile) => (
                  <div
                    key={profile.id}
                    className="border border-[#252522]/20 p-5 space-y-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="text-base font-medium text-[#111111]">
                            {profile.profile_label}
                          </h4>
                          <span className="border border-[#252522]/20 px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
                            v{profile.measurement_version}
                          </span>
                          {profile.active_configuration_count > 0 && (
                            <span className="border border-[#111111] bg-[#EAE8E2] px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-[#111111]">
                              Used by {profile.active_configuration_count} active config
                              {profile.active_configuration_count === 1 ? "" : "s"}
                            </span>
                          )}
                        </div>
                        <p className="mt-1 text-[11px] text-[#888780]">
                          Updated {formatShortDate(profile.updated_at)} · AES-256-GCM Key v
                          {profile.key_version}
                        </p>
                      </div>

                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => startEditing(profile)}
                          className="inline-flex items-center gap-1 border border-[#252522]/25 px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#111111] hover:border-[#111111]"
                        >
                          <Pencil className="h-3 w-3" />
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteProfile(profile)}
                          aria-label={`Delete ${profile.profile_label}`}
                          className="inline-flex items-center gap-1 border border-[#792F36]/30 px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#792F36] hover:bg-[#792F36]/10"
                        >
                          <Trash2 className="h-3 w-3" />
                          Delete
                        </button>
                      </div>
                    </div>

                    <dl className="grid grid-cols-2 gap-3 border-t border-[#EAE8E2] pt-3 sm:grid-cols-3 text-xs">
                      {Object.entries(profile.measurements).map(([k, v]) => (
                        <div key={k}>
                          <dt className="text-[#888780]">{formatFieldLabel(k)}</dt>
                          <dd className="font-medium text-[#111111]">{v} cm</dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </section>

      {/* Section 3: Immutable Consent Audit History */}
      <section aria-labelledby="consent-audit-heading" className="space-y-4 border-t border-[#EAE8E2] pt-8">
        <h2
          id="consent-audit-heading"
          className="text-xs font-semibold uppercase tracking-[0.18em] text-[#111111]"
        >
          Consent Audit History
        </h2>
        {auditHistory.length === 0 ? (
          <p className="text-xs text-[#888780]">No consent events recorded yet.</p>
        ) : (
          <div className="overflow-x-auto border border-[#EAE8E2]">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#EAE8E2] bg-[#EAE8E2]/35 text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                <tr>
                  <th className="px-4 py-3 font-medium">Consent Type</th>
                  <th className="px-4 py-3 font-medium">Action</th>
                  <th className="px-4 py-3 font-medium">Policy</th>
                  <th className="px-4 py-3 font-medium">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAE8E2]">
                {auditHistory.map((entry) => (
                  <tr key={entry.id}>
                    <td className="px-4 py-3 font-medium text-[#111111]">
                      {entry.consent_type}
                    </td>
                    <td className="px-4 py-3 text-[#252522]">{entry.action}</td>
                    <td className="px-4 py-3 text-[#888780]">{entry.policy_version}</td>
                    <td className="px-4 py-3 text-[#888780]">
                      {formatShortDate(entry.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
