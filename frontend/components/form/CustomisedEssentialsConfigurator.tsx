"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Check, ChevronLeft, ChevronRight, Lock, AlertCircle, ShieldCheck } from "lucide-react";
import type {
  BespokeOption,
  Customer,
  CustomerConsent,
  FormConfigurationPreview,
  FormFabric,
  FormPattern,
  FormProductOptions,
  MeasurementProfile,
  ProductDetail,
} from "@/types/commerce";
import { ApiClientError, commerceApi } from "@/lib/api-client";
import { formatINR } from "@/lib/format";
import { useCart } from "@/hooks/useCart";
import { MediaFrame } from "@/components/shared/MediaFrame";

interface CustomisedEssentialsConfiguratorProps {
  product: ProductDetail;
  options: FormProductOptions;
}

type StepIndex = 0 | 1 | 2 | 3 | 4;

const STEPS = [
  "1. Base Pattern",
  "2. Fabric",
  "3. Fit & Craft",
  "4. Measurements",
  "5. Summary",
] as const;

function parseMeasurementSchema(schema: Record<string, unknown> | undefined) {
  const required = Array.isArray(schema?.required)
    ? (schema.required as string[])
    : [];
  const optional = Array.isArray(schema?.optional)
    ? (schema.optional as string[])
    : [];
  const bounds =
    schema?.bounds && typeof schema.bounds === "object"
      ? (schema.bounds as Record<string, [number, number]>)
      : {};
  return { required, optional, bounds };
}

function formatMeasurementLabel(key: string): string {
  return key
    .replace(/_cm$/, "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export function CustomisedEssentialsConfigurator({
  product,
  options,
}: CustomisedEssentialsConfiguratorProps) {
  const { addConfiguredItem } = useCart();

  const [step, setStep] = useState<StepIndex>(0);
  const [selectedPatternId, setSelectedPatternId] = useState<string>(
    options.patterns[0]?.id ?? ""
  );
  const [selectedFabricId, setSelectedFabricId] = useState<string>(() => {
    const firstPattern = options.patterns[0];
    const neededMm = firstPattern?.fabric_consumption_mm ?? 0;
    const firstEligible = options.fabrics.find(
      (f) => f.eligible && f.available_meters_mm >= neededMm && f.available_meters_mm > 0
    );
    return firstEligible?.id ?? "";
  });

  // Map group.id -> option.id[] (single select per group for deterministic essentials)
  const [selectedOptionsByGroup, setSelectedOptionsByGroup] = useState<Record<string, string>>(
    () => {
      const initial: Record<string, string> = {};
      const firstPatternCode = options.patterns[0]?.pattern_code;
      for (const group of options.option_groups) {
        if (group.is_required) {
          const validOption = group.options.find(
            (opt) =>
              opt.eligible &&
              (!opt.compatible_pattern_codes?.length ||
                (firstPatternCode && opt.compatible_pattern_codes.includes(firstPatternCode)))
          );
          if (validOption) {
            initial[group.id] = validOption.id;
          }
        }
      }
      return initial;
    }
  );

  // Auth, Consent & Measurement state (never persisted in localStorage/sessionStorage/URLs)
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [consents, setConsents] = useState<CustomerConsent[]>([]);
  const [measurements, setMeasurements] = useState<MeasurementProfile[]>([]);
  const [selectedMeasurementId, setSelectedMeasurementId] = useState<string>("");
  const [consentChecked, setConsentChecked] = useState(false);
  const [consentSubmitting, setConsentSubmitting] = useState(false);

  // New measurement profile form (in-memory React state only)
  const [newProfileLabel, setNewProfileLabel] = useState("Tailored Fit Profile");
  const [newMeasurements, setNewMeasurements] = useState<Record<string, string>>({});
  const [measurementSubmitting, setMeasurementSubmitting] = useState(false);
  const [measurementError, setMeasurementError] = useState<string | null>(null);

  // Server-calculated pricing preview state
  const [preview, setPreview] = useState<FormConfigurationPreview | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);

  // Submission state
  const [quantity, setQuantity] = useState(1);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [priceChangedNotice, setPriceChangedNotice] = useState<string | null>(null);

  const selectedPattern: FormPattern | undefined = useMemo(
    () => options.patterns.find((p) => p.id === selectedPatternId),
    [options.patterns, selectedPatternId]
  );

  const selectedFabric: FormFabric | undefined = useMemo(
    () => options.fabrics.find((f) => f.id === selectedFabricId),
    [options.fabrics, selectedFabricId]
  );

  const selectedOptionIds = useMemo(
    () => Object.values(selectedOptionsByGroup).filter(Boolean),
    [selectedOptionsByGroup]
  );

  const selectedOptionsList = useMemo(() => {
    const allOpts = options.option_groups.flatMap((g) => g.options);
    return selectedOptionIds
      .map((id) => allOpts.find((o) => o.id === id))
      .filter((o): o is BespokeOption => Boolean(o));
  }, [options.option_groups, selectedOptionIds]);

  const measurementSchema = useMemo(
    () => parseMeasurementSchema(selectedPattern?.measurement_schema),
    [selectedPattern]
  );

  const hasMeasurementStorageConsent = useMemo(
    () =>
      consents.some(
        (c) => c.consent_type === "MEASUREMENT_STORAGE" && c.granted === true
      ),
    [consents]
  );

  // Load auth + consents + measurements on mount
  useEffect(() => {
    let active = true;
    async function loadAccountState() {
      try {
        const me = await commerceApi.getMe();
        if (!active) return;
        setCustomer(me);
        const [consentList, profileList] = await Promise.all([
          commerceApi.getConsents(),
          commerceApi.getMeasurements(),
        ]);
        if (!active) return;
        setConsents(consentList);
        setMeasurements(profileList);
        if (profileList.length > 0) {
          setSelectedMeasurementId(profileList[0].id);
        }
      } catch {
        if (!active) return;
        setCustomer(null);
      } finally {
        if (active) setAuthChecked(true);
      }
    }
    loadAccountState();
    return () => {
      active = false;
    };
  }, []);

  // Re-fetch authoritative server price preview whenever configuration changes
  const fetchPreview = useCallback(async () => {
    if (!selectedPatternId || !selectedFabricId) {
      setPreview(null);
      return;
    }
    setPreviewLoading(true);
    setPreviewError(null);
    try {
      const data = await commerceApi.previewFormConfiguration({
        product_slug: options.slug,
        pattern_id: selectedPatternId,
        fabric_id: selectedFabricId,
        option_ids: selectedOptionIds,
        measurement_profile_id: selectedMeasurementId || undefined,
      });
      setPreview(data);
    } catch (err) {
      setPreviewError(
        err instanceof Error ? err.message : "Unable to calculate server price."
      );
      setPreview(null);
    } finally {
      setPreviewLoading(false);
    }
  }, [
    options.slug,
    selectedPatternId,
    selectedFabricId,
    selectedOptionIds,
    selectedMeasurementId,
  ]);

  useEffect(() => {
    let active = true;
    if (!selectedPatternId || !selectedFabricId) {
      return () => {
        active = false;
      };
    }
    commerceApi
      .previewFormConfiguration({
        product_slug: options.slug,
        pattern_id: selectedPatternId,
        fabric_id: selectedFabricId,
        option_ids: selectedOptionIds,
        measurement_profile_id: selectedMeasurementId || undefined,
      })
      .then((data) => {
        if (!active) return;
        setPreview(data);
        setPreviewError(null);
      })
      .catch((err) => {
        if (!active) return;
        setPreviewError(
          err instanceof Error ? err.message : "Unable to calculate server price."
        );
        setPreview(null);
      });
    return () => {
      active = false;
    };
  }, [
    options.slug,
    selectedPatternId,
    selectedFabricId,
    selectedOptionIds,
    selectedMeasurementId,
  ]);

  // Clear incompatible options if pattern changes
  const handleSelectPattern = (patternId: string) => {
    setSelectedPatternId(patternId);
    const pat = options.patterns.find((p) => p.id === patternId);
    if (!pat) return;

    setSelectedOptionsByGroup((prev) => {
      const next: Record<string, string> = {};
      for (const group of options.option_groups) {
        const currentOptId = prev[group.id];
        if (!currentOptId) continue;
        const opt = group.options.find((o) => o.id === currentOptId);
        const compatible =
          opt &&
          (!opt.compatible_pattern_codes?.length ||
            opt.compatible_pattern_codes.includes(pat.pattern_code));
        if (compatible) {
          next[group.id] = currentOptId;
        }
      }
      return next;
    });
  };

  const isOptionCompatible = (option: BespokeOption): { ok: boolean; reason?: string } => {
    if (!option.eligible) {
      return { ok: false, reason: `Requires ${option.required_membership_tier} tier` };
    }
    if (
      option.compatible_pattern_codes?.length &&
      selectedPattern &&
      !option.compatible_pattern_codes.includes(selectedPattern.pattern_code)
    ) {
      return { ok: false, reason: `Not compatible with ${selectedPattern.garment_type}` };
    }
    if (option.incompatible_option_codes?.length) {
      const conflict = selectedOptionsList.find(
        (sel) =>
          sel.id !== option.id &&
          option.incompatible_option_codes?.includes(sel.option_code)
      );
      if (conflict) {
        return { ok: false, reason: `Incompatible with ${conflict.label}` };
      }
    }
    return { ok: true };
  };

  const handleToggleOption = (groupId: string, optionId: string, isRequired: boolean) => {
    setSelectedOptionsByGroup((prev) => {
      if (prev[groupId] === optionId) {
        if (isRequired) return prev;
        const next = { ...prev };
        delete next[groupId];
        return next;
      }
      return { ...prev, [groupId]: optionId };
    });
  };

  const handleGrantConsent = async () => {
    if (!consentChecked) return;
    setConsentSubmitting(true);
    setMeasurementError(null);
    try {
      const updated = await commerceApi.updateConsent({
        consent_type: "MEASUREMENT_STORAGE",
        granted: true,
        policy_version: "2026-01",
      });
      setConsents((prev) => [
        ...prev.filter((c) => c.consent_type !== "MEASUREMENT_STORAGE"),
        updated,
      ]);
      const profiles = await commerceApi.getMeasurements();
      setMeasurements(profiles);
    } catch (err) {
      setMeasurementError(
        err instanceof Error ? err.message : "Unable to record measurement consent."
      );
    } finally {
      setConsentSubmitting(false);
    }
  };

  const handleSaveMeasurements = async (e: React.FormEvent) => {
    e.preventDefault();
    setMeasurementError(null);

    const parsed: Record<string, number> = {};
    const allFields = [...measurementSchema.required, ...measurementSchema.optional];

    for (const key of measurementSchema.required) {
      const raw = newMeasurements[key];
      if (!raw || raw.trim() === "") {
        setMeasurementError(`${formatMeasurementLabel(key)} is required.`);
        return;
      }
    }

    for (const key of allFields) {
      const raw = newMeasurements[key];
      if (!raw || raw.trim() === "") continue;
      const num = Number(raw);
      if (Number.isNaN(num) || num <= 0) {
        setMeasurementError(`${formatMeasurementLabel(key)} must be a valid positive number.`);
        return;
      }
      const b = measurementSchema.bounds[key];
      if (Array.isArray(b) && b.length === 2) {
        if (num < b[0]) {
          setMeasurementError(
            `${formatMeasurementLabel(key)} must be at least ${b[0]} cm.`
          );
          return;
        }
        if (num > b[1]) {
          setMeasurementError(
            `${formatMeasurementLabel(key)} must be at most ${b[1]} cm.`
          );
          return;
        }
      }
      parsed[key] = num;
    }

    setMeasurementSubmitting(true);
    try {
      const created = await commerceApi.createMeasurement({
        profile_label: newProfileLabel.trim() || "Custom Fit",
        measurements: parsed,
      });
      setMeasurements((prev) => [created, ...prev]);
      setSelectedMeasurementId(created.id);
      setNewMeasurements({});
    } catch (err) {
      setMeasurementError(
        err instanceof Error ? err.message : "Unable to save encrypted measurements."
      );
    } finally {
      setMeasurementSubmitting(false);
    }
  };

  const missingRequiredGroups = useMemo(
    () =>
      options.option_groups.filter(
        (g) => g.is_required && !selectedOptionsByGroup[g.id]
      ),
    [options.option_groups, selectedOptionsByGroup]
  );

  const needsMeasurementProfile = measurementSchema.required.length > 0;
  const canSubmitToBag =
    Boolean(selectedPatternId) &&
    Boolean(selectedFabricId) &&
    missingRequiredGroups.length === 0 &&
    (!needsMeasurementProfile || Boolean(selectedMeasurementId)) &&
    Boolean(customer) &&
    !submitting;

  const handleAddToBag = async () => {
    setSubmitError(null);
    setPriceChangedNotice(null);
    setSubmitting(true);

    try {
      const config = await commerceApi.createFormConfiguration({
        product_slug: options.slug,
        pattern_id: selectedPatternId,
        fabric_id: selectedFabricId,
        option_ids: selectedOptionIds,
        measurement_profile_id: selectedMeasurementId || undefined,
      });
      const added = await addConfiguredItem(config.id, quantity);
      if (!added) {
        setSubmitError("Configuration was created, but adding to bag failed.");
      }
    } catch (err) {
      if (err instanceof ApiClientError) {
        if (err.status === 409) {
          setPriceChangedNotice(
            `${err.message} We have refreshed your server-calculated price breakdown below. Please review and confirm again.`
          );
          await fetchPreview();
        } else if (err.status === 403) {
          setSubmitError(
            `Access or consent requirement not met: ${err.message}`
          );
        } else {
          setSubmitError(err.message);
        }
      } else {
        setSubmitError(
          err instanceof Error ? err.message : "Unable to save configuration."
        );
      }
    } finally {
      setSubmitting(false);
    }
  };

  const primaryImage = product.images[0]?.image_path ?? null;

  return (
    <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-12">
      {/* Left column: Guided Configuration Steps */}
      <div className="lg:col-span-8">
        {/* Step Progress Bar */}
        <nav aria-label="Configuration steps" className="mb-8 border-b border-[#252522]/15 pb-4">
          <ol className="flex flex-wrap gap-2 sm:gap-3">
            {STEPS.map((label, idx) => {
              const stepIdx = idx as StepIndex;
              const isCurrent = step === stepIdx;
              return (
                <li key={label}>
                  <button
                    type="button"
                    onClick={() => setStep(stepIdx)}
                    className={`px-3 py-1.5 text-[11px] uppercase tracking-[0.16em] transition-colors ${
                      isCurrent
                        ? "border border-[#111111] bg-[#111111] text-[#F5F3EE]"
                        : "border border-[#252522]/20 bg-transparent text-[#252522] hover:border-[#252522]"
                    }`}
                  >
                    {label}
                  </button>
                </li>
              );
            })}
          </ol>
        </nav>

        {/* Step 0: Base Pattern */}
        {step === 0 && (
          <section aria-labelledby="step-pattern-heading" className="space-y-6">
            <div>
              <h2
                id="step-pattern-heading"
                className="text-xl font-medium tracking-tight text-[#111111]"
              >
                Select Base Pattern
              </h2>
              <p className="mt-1 text-sm text-[#888780]">
                Choose the architectural block and silhouette for your garment.
              </p>
            </div>

            {options.patterns.length === 0 ? (
              <p className="border border-[#252522]/15 p-6 text-sm text-[#888780]">
                No base patterns are currently configured for this garment.
              </p>
            ) : (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                {options.patterns.map((pat) => {
                  const isSelected = pat.id === selectedPatternId;
                  const reqs = parseMeasurementSchema(pat.measurement_schema).required;
                  return (
                    <button
                      key={pat.id}
                      type="button"
                      onClick={() => handleSelectPattern(pat.id)}
                      className={`flex flex-col justify-between border p-5 text-left transition-colors ${
                        isSelected
                          ? "border-[#111111] bg-[#EAE8E2]/60"
                          : "border-[#252522]/20 hover:border-[#252522]/60"
                      }`}
                    >
                      <div>
                        <div className="flex items-start justify-between gap-2">
                          <span className="text-base font-medium text-[#111111]">
                            {pat.garment_type}
                          </span>
                          {isSelected && <Check className="h-4 w-4 text-[#111111]" />}
                        </div>
                        <p className="mt-1 text-xs uppercase tracking-[0.14em] text-[#888780]">
                          {pat.pattern_code} · v{pat.pattern_version}
                        </p>
                      </div>
                      <div className="mt-4 space-y-1 border-t border-[#252522]/10 pt-3 text-xs text-[#252522]">
                        <p>
                          Fabric requirement: {(pat.fabric_consumption_mm / 1000).toFixed(2)} m
                        </p>
                        <p className="text-[#888780]">
                          {reqs.length > 0
                            ? `Requires: ${reqs.map(formatMeasurementLabel).join(", ")}`
                            : "Standard pattern block"}
                        </p>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {/* Step 1: Fabric Selection */}
        {step === 1 && (
          <section aria-labelledby="step-fabric-heading" className="space-y-6">
            <div>
              <h2
                id="step-fabric-heading"
                className="text-xl font-medium tracking-tight text-[#111111]"
              >
                Select Fabric &amp; Material
              </h2>
              <p className="mt-1 text-sm text-[#888780]">
                Mill-sourced cloths reserved strictly upon order confirmation.
              </p>
            </div>

            {options.fabrics.length === 0 ? (
              <p className="border border-[#252522]/15 p-6 text-sm text-[#888780]">
                No fabrics are currently available for this garment.
              </p>
            ) : (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                {options.fabrics.map((fabric) => {
                  const neededMm = selectedPattern?.fabric_consumption_mm ?? 0;
                  const inStock =
                    fabric.available_meters_mm > 0 &&
                    fabric.available_meters_mm >= neededMm;
                  const disabled = !fabric.eligible || !inStock;
                  const isSelected = fabric.id === selectedFabricId;

                  return (
                    <button
                      key={fabric.id}
                      type="button"
                      disabled={disabled}
                      onClick={() => setSelectedFabricId(fabric.id)}
                      className={`flex flex-col justify-between border p-5 text-left transition-colors ${
                        disabled
                          ? "cursor-not-allowed border-[#252522]/10 bg-[#EAE8E2]/30 opacity-60"
                          : isSelected
                            ? "border-[#111111] bg-[#EAE8E2]/60"
                            : "border-[#252522]/20 hover:border-[#252522]/60"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="space-y-1">
                          <span className="text-base font-medium text-[#111111]">
                            {fabric.name}
                          </span>
                          <p className="text-xs text-[#888780]">
                            {fabric.composition} · {fabric.material_code}
                          </p>
                        </div>
                        {isSelected && <Check className="h-4 w-4 shrink-0 text-[#111111]" />}
                      </div>

                      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#252522]/10 pt-3 text-xs">
                        <span className="font-medium text-[#111111]">
                          {fabric.surcharge_paise > 0
                            ? `+ ${formatINR(fabric.surcharge_paise)}`
                            : "Included"}
                        </span>
                        {!fabric.eligible ? (
                          <span className="inline-flex items-center gap-1 text-[#888780]">
                            <Lock className="h-3 w-3" />
                            Requires {fabric.required_membership_tier}
                          </span>
                        ) : !inStock ? (
                          <span className="text-[#8B3A3A]">Unavailable — Out of stock</span>
                        ) : (
                          <span className="text-[#888780]">
                            {(fabric.available_meters_mm / 1000).toFixed(1)} m available
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {/* Step 2: Fit, Construction, Finishing & Personalisation */}
        {step === 2 && (
          <section aria-labelledby="step-options-heading" className="space-y-8">
            <div>
              <h2
                id="step-options-heading"
                className="text-xl font-medium tracking-tight text-[#111111]"
              >
                Fit, Construction &amp; Finishing
              </h2>
              <p className="mt-1 text-sm text-[#888780]">
                Tailor construction details and personalisation options compatible with{" "}
                {selectedPattern?.garment_type ?? "your pattern"}.
              </p>
            </div>

            {options.option_groups.length === 0 ? (
              <p className="border border-[#252522]/15 p-6 text-sm text-[#888780]">
                No customisation option groups are defined for this garment.
              </p>
            ) : (
              options.option_groups.map((group) => (
                <div key={group.id} className="space-y-3 border-t border-[#252522]/15 pt-6">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-medium uppercase tracking-[0.16em] text-[#111111]">
                      {group.name}
                    </h3>
                    <span className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
                      {group.is_required ? "Required" : "Optional"}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {group.options.map((opt) => {
                      const compat = isOptionCompatible(opt);
                      const isSelected = selectedOptionsByGroup[group.id] === opt.id;
                      return (
                        <button
                          key={opt.id}
                          type="button"
                          disabled={!compat.ok}
                          onClick={() =>
                            handleToggleOption(group.id, opt.id, group.is_required)
                          }
                          className={`flex flex-col justify-between border p-4 text-left transition-colors ${
                            !compat.ok
                              ? "cursor-not-allowed border-[#252522]/10 bg-[#EAE8E2]/30 opacity-60"
                              : isSelected
                                ? "border-[#111111] bg-[#EAE8E2]/60"
                                : "border-[#252522]/20 hover:border-[#252522]/60"
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <span className="text-sm font-medium text-[#111111]">
                              {opt.label}
                            </span>
                            {isSelected && <Check className="h-4 w-4 text-[#111111]" />}
                          </div>
                          <div className="mt-3 flex items-center justify-between text-xs">
                            <span className="text-[#252522]">
                              {opt.surcharge_paise > 0
                                ? `+ ${formatINR(opt.surcharge_paise)}`
                                : "Included"}
                            </span>
                            {!compat.ok && (
                              <span className="text-[#8B3A3A]">{compat.reason}</span>
                            )}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))
            )}
          </section>
        )}

        {/* Step 3: Measurements & Consent */}
        {step === 3 && (
          <section aria-labelledby="step-measurements-heading" className="space-y-6">
            <div>
              <h2
                id="step-measurements-heading"
                className="text-xl font-medium tracking-tight text-[#111111]"
              >
                Measurements &amp; Privacy Consent
              </h2>
              <p className="mt-1 text-sm text-[#888780]">
                Personal measurements are encrypted with AES-256-GCM and never stored in browser
                storage or URLs.
              </p>
            </div>

            {!authChecked ? (
              <p className="text-sm text-[#888780]">Checking account session...</p>
            ) : !customer ? (
              <div className="border border-[#252522]/20 bg-[#EAE8E2]/40 p-6 space-y-4">
                <div className="flex items-start gap-3">
                  <Lock className="mt-0.5 h-4 w-4 shrink-0 text-[#252522]" />
                  <div className="space-y-1">
                    <p className="text-sm font-medium text-[#111111]">
                      Sign in required to store encrypted measurements
                    </p>
                    <p className="text-xs text-[#888780]">
                      You can continue previewing your garment options and server-calculated
                      pricing as a guest. Sign in when you are ready to grant measurement
                      consent and add your configured piece to the bag.
                    </p>
                  </div>
                </div>
                <Link
                  href={`/account?next=/form/${options.slug}`}
                  className="inline-block border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.18em] text-[#F5F3EE] hover:bg-[#252522]"
                >
                  Sign In / Create Account
                </Link>
              </div>
            ) : !hasMeasurementStorageConsent ? (
              <div className="border border-[#252522]/20 bg-[#EAE8E2]/40 p-6 space-y-4">
                <div className="flex items-start gap-3">
                  <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#252522]" />
                  <div className="space-y-2">
                    <p className="text-sm font-medium text-[#111111]">
                      Explicit Measurement Storage Consent
                    </p>
                    <p className="text-xs leading-relaxed text-[#252522]">
                      AUREN encrypts your measurement profile at rest using AES-256-GCM.
                      Measurements are used solely to validate and craft your made-to-order
                      garments and are never shared with analytics or AI services. You may
                      revoke consent at any time.
                    </p>
                  </div>
                </div>

                <label className="flex items-start gap-2.5 text-xs text-[#111111]">
                  <input
                    type="checkbox"
                    checked={consentChecked}
                    onChange={(e) => setConsentChecked(e.target.checked)}
                    className="mt-0.5 h-4 w-4 accent-[#111111]"
                  />
                  <span>
                    I explicitly consent to AUREN storing my encrypted measurement profile
                    (Policy v2026-01).
                  </span>
                </label>

                {measurementError && (
                  <p className="text-xs text-[#8B3A3A]">{measurementError}</p>
                )}

                <button
                  type="button"
                  disabled={!consentChecked || consentSubmitting}
                  onClick={handleGrantConsent}
                  className="border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.18em] text-[#F5F3EE] disabled:opacity-40"
                >
                  {consentSubmitting ? "Recording Consent..." : "Grant Consent & Continue"}
                </button>
              </div>
            ) : (
              <div className="space-y-6">
                {measurements.length > 0 && (
                  <div className="space-y-3">
                    <p className="text-xs uppercase tracking-[0.16em] text-[#888780]">
                      Saved Encrypted Profiles
                    </p>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      {measurements.map((profile) => {
                        const isSelected = profile.id === selectedMeasurementId;
                        return (
                          <button
                            key={profile.id}
                            type="button"
                            onClick={() => setSelectedMeasurementId(profile.id)}
                            className={`flex items-center justify-between border p-4 text-left ${
                              isSelected
                                ? "border-[#111111] bg-[#EAE8E2]/60"
                                : "border-[#252522]/20 hover:border-[#252522]/60"
                            }`}
                          >
                            <div>
                              <p className="text-sm font-medium text-[#111111]">
                                {profile.profile_label}
                              </p>
                              <p className="text-xs text-[#888780]">
                                Version v{profile.measurement_version}
                                {profile.active_configuration_count > 0
                                  ? ` · Used in ${profile.active_configuration_count} config(s)`
                                  : ""}
                              </p>
                            </div>
                            {isSelected && <Check className="h-4 w-4 text-[#111111]" />}
                          </button>
                        );
                      })}
                    </div>
                    <Link
                      href="/account/measurements"
                      className="inline-block text-[11px] uppercase tracking-[0.14em] text-[#252522] underline hover:text-[#111111]"
                    >
                      Manage or Edit Profiles &amp; Consent
                    </Link>
                  </div>
                )}

                <form
                  onSubmit={handleSaveMeasurements}
                  className="space-y-4 border border-[#252522]/15 p-5"
                >
                  <p className="text-xs uppercase tracking-[0.16em] text-[#111111]">
                    Create New Measurement Profile
                  </p>
                  <div>
                    <label className="block text-xs text-[#252522]">Profile Label</label>
                    <input
                      type="text"
                      value={newProfileLabel}
                      onChange={(e) => setNewProfileLabel(e.target.value)}
                      className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                    />
                  </div>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    {[...measurementSchema.required, ...measurementSchema.optional].map(
                      (field) => {
                        const isReq = measurementSchema.required.includes(field);
                        const b = measurementSchema.bounds[field];
                        return (
                          <div key={field}>
                            <label className="block text-xs text-[#252522]">
                              {formatMeasurementLabel(field)}{" "}
                              {isReq ? "*" : "(Optional)"}{" "}
                              {Array.isArray(b) && b.length === 2
                                ? `(${b[0]}–${b[1]} cm)`
                                : "(cm)"}
                            </label>
                            <input
                              type="number"
                              step="0.1"
                              value={newMeasurements[field] ?? ""}
                              onChange={(e) =>
                                setNewMeasurements((prev) => ({
                                  ...prev,
                                  [field]: e.target.value,
                                }))
                              }
                              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
                            />
                          </div>
                        );
                      }
                    )}
                  </div>

                  {measurementError && (
                    <p className="text-xs text-[#8B3A3A]">{measurementError}</p>
                  )}

                  <button
                    type="submit"
                    disabled={measurementSubmitting}
                    className="border border-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.18em] text-[#111111] hover:bg-[#111111] hover:text-[#F5F3EE] disabled:opacity-40"
                  >
                    {measurementSubmitting ? "Encrypting & Saving..." : "Save Encrypted Profile"}
                  </button>
                </form>
              </div>
            )}
          </section>
        )}

        {/* Step 4: Summary */}
        {step === 4 && (
          <section aria-labelledby="step-summary-heading" className="space-y-6">
            <div>
              <h2
                id="step-summary-heading"
                className="text-xl font-medium tracking-tight text-[#111111]"
              >
                Configuration Summary
              </h2>
              <p className="mt-1 text-sm text-[#888780]">
                Review your selections and server-authoritative pricing before adding to bag.
              </p>
            </div>

            <div className="divide-y divide-[#252522]/15 border border-[#252522]/15">
              <div className="flex items-center justify-between p-4">
                <span className="text-xs uppercase tracking-[0.14em] text-[#888780]">
                  Base Pattern
                </span>
                <span className="text-sm font-medium text-[#111111]">
                  {selectedPattern?.garment_type ?? "Not selected"}
                </span>
              </div>
              <div className="flex items-center justify-between p-4">
                <span className="text-xs uppercase tracking-[0.14em] text-[#888780]">
                  Fabric
                </span>
                <span className="text-sm font-medium text-[#111111]">
                  {selectedFabric
                    ? `${selectedFabric.name} (${selectedFabric.material_code})`
                    : "Not selected"}
                </span>
              </div>
              <div className="flex items-start justify-between gap-4 p-4">
                <span className="text-xs uppercase tracking-[0.14em] text-[#888780]">
                  Options
                </span>
                <div className="text-right text-sm text-[#111111]">
                  {selectedOptionsList.length > 0
                    ? selectedOptionsList.map((o) => o.label).join(", ")
                    : "Standard configuration"}
                </div>
              </div>
              <div className="flex items-center justify-between p-4">
                <span className="text-xs uppercase tracking-[0.14em] text-[#888780]">
                  Measurement Profile
                </span>
                <span className="text-sm font-medium text-[#111111]">
                  {measurements.find((m) => m.id === selectedMeasurementId)?.profile_label ??
                    (needsMeasurementProfile ? "Required before checkout" : "Standard")}
                </span>
              </div>
            </div>
          </section>
        )}

        {/* Step Navigation Buttons */}
        <div className="mt-8 flex items-center justify-between border-t border-[#252522]/15 pt-6">
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1) as StepIndex)}
            className="inline-flex items-center gap-1.5 border border-[#252522]/25 px-4 py-2 text-xs uppercase tracking-[0.16em] text-[#252522] disabled:opacity-30"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            Previous
          </button>

          {step < 4 && (
            <button
              type="button"
              onClick={() => setStep((s) => Math.min(4, s + 1) as StepIndex)}
              className="inline-flex items-center gap-1.5 border border-[#111111] bg-[#111111] px-5 py-2 text-xs uppercase tracking-[0.16em] text-[#F5F3EE]"
            >
              Next Step
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>

      {/* Right column: Product Preview & Authoritative Server Price Breakdown */}
      <aside className="lg:col-span-4">
        <div className="sticky top-24 space-y-6 border border-[#252522]/15 bg-[#EAE8E2]/35 p-6">
          <div className="w-full overflow-hidden">
            <MediaFrame
              imagePath={primaryImage}
              alt={product.name}
              label={product.name}
              sublabel="Customised Essentials"
              aspectClass="aspect-[3/4]"
            />
          </div>

          <div className="space-y-3 border-t border-[#252522]/15 pt-4">
            <h3 className="text-xs font-medium uppercase tracking-[0.18em] text-[#111111]">
              Server Price Breakdown
            </h3>

            {previewLoading ? (
              <p className="text-xs text-[#888780]">Calculating authoritative price...</p>
            ) : previewError ? (
              <p className="text-xs text-[#8B3A3A]">{previewError}</p>
            ) : preview ? (
              <dl className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <dt className="text-[#888780]">Base Garment</dt>
                  <dd className="text-[#111111]">
                    {formatINR(preview.price_breakdown.base_product_price_paise)}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#888780]">Fabric Surcharge</dt>
                  <dd className="text-[#111111]">
                    {formatINR(preview.price_breakdown.fabric_surcharge_paise)}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#888780]">Construction &amp; Finishing</dt>
                  <dd className="text-[#111111]">
                    {formatINR(preview.price_breakdown.construction_and_finishing_paise)}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#888780]">Personalisation</dt>
                  <dd className="text-[#111111]">
                    {formatINR(preview.price_breakdown.personalisation_paise)}
                  </dd>
                </div>
                {preview.price_breakdown.bespoke_development_paise > 0 && (
                  <div className="flex justify-between">
                    <dt className="text-[#888780]">Bespoke Development</dt>
                    <dd className="text-[#111111]">
                      {formatINR(preview.price_breakdown.bespoke_development_paise)}
                    </dd>
                  </div>
                )}
                <div className="flex justify-between border-t border-[#252522]/15 pt-2 text-sm font-medium">
                  <dt className="text-[#111111]">Total Unit Price</dt>
                  <dd className="text-[#111111]" data-testid="form-total-price">
                    {formatINR(preview.computed_unit_price_paise)}
                  </dd>
                </div>
              </dl>
            ) : (
              <p className="text-xs text-[#888780]">
                Select a pattern and fabric to preview server-calculated pricing.
              </p>
            )}
          </div>

          {priceChangedNotice && (
            <div className="flex items-start gap-2 border border-[#252522] bg-[#F5F3EE] p-3 text-xs text-[#111111]">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{priceChangedNotice}</span>
            </div>
          )}

          {submitError && (
            <div className="flex items-start gap-2 border border-[#8B3A3A]/40 bg-[#8B3A3A]/10 p-3 text-xs text-[#8B3A3A]">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{submitError}</span>
            </div>
          )}

          <div className="space-y-3 border-t border-[#252522]/15 pt-4">
            <div className="flex items-center justify-between">
              <label htmlFor="form-qty" className="text-xs uppercase tracking-[0.14em] text-[#888780]">
                Quantity
              </label>
              <select
                id="form-qty"
                value={quantity}
                onChange={(e) => setQuantity(Number(e.target.value))}
                className="border border-[#252522]/25 bg-transparent px-2.5 py-1 text-xs text-[#111111]"
              >
                {[1, 2, 3, 4, 5].map((q) => (
                  <option key={q} value={q}>
                    {q}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              disabled={!canSubmitToBag}
              onClick={handleAddToBag}
              className="w-full border border-[#111111] bg-[#111111] px-6 py-3.5 text-xs uppercase tracking-[0.2em] text-[#F5F3EE] transition-colors hover:bg-[#252522] disabled:cursor-not-allowed disabled:opacity-40"
            >
              {submitting ? "Saving Configuration..." : "Add Configured Piece to Bag"}
            </button>

            {!customer && authChecked && (
              <p className="text-[11px] text-[#888780]">
                Sign in on Step 4 (Measurements) to save your configuration and add to bag.
              </p>
            )}
          </div>
        </div>
      </aside>
    </div>
  );
}
