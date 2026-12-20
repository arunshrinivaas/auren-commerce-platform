"use client";

import Link from "next/link";
import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AlertCircle, CheckCircle2, Lock, ShieldCheck } from "lucide-react";

import { useCart } from "@/hooks/useCart";
import { ApiClientError, commerceApi } from "@/lib/api-client";
import { formatINR, formatShortDate } from "@/lib/format";
import type {
  BespokeCommissionDetail,
  CustomerConsent,
  FormConfigurationPreview,
  FormProductOptions,
  MeasurementProfile,
} from "@/types/commerce";

interface BespokeCommissionDetailViewProps {
  commissionId: string;
}

export function BespokeCommissionDetailView({
  commissionId,
}: BespokeCommissionDetailViewProps) {
  const { addConfiguredItem } = useCart();

  const [detail, setDetail] = useState<BespokeCommissionDetail | null>(null);
  const [consents, setConsents] = useState<CustomerConsent[]>([]);
  const [measurements, setMeasurements] = useState<MeasurementProfile[]>([]);
  const [formOptions, setFormOptions] = useState<FormProductOptions | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Revision approval & request state
  const [approveChecked, setApproveChecked] = useState(false);
  const [approvalNotes, setApprovalNotes] = useState("");
  const [revisionRequestNotes, setRevisionRequestNotes] = useState("");
  const [actionBusy, setActionBusy] = useState(false);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  // Final configuration & checkout state (only active once CLIENT_APPROVED)
  const [selectedPatternId, setSelectedPatternId] = useState("");
  const [selectedFabricId, setSelectedFabricId] = useState("");
  const [selectedOptionIds, setSelectedOptionIds] = useState<string[]>([]);
  const [selectedMeasurementId, setSelectedMeasurementId] = useState("");
  const [preview, setPreview] = useState<FormConfigurationPreview | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [checkoutBusy, setCheckoutBusy] = useState(false);
  const [priceNotice, setPriceNotice] = useState<string | null>(null);

  const loadCommission = useCallback(async () => {
    const [comm, cList, mList] = await Promise.all([
      commerceApi.getBespokeCommissionDetail(commissionId),
      commerceApi.getConsents(),
      commerceApi.getMeasurements(),
    ]);
    setDetail(comm);
    setConsents(cList);
    setMeasurements(mList);
    if (mList.length > 0 && !selectedMeasurementId) {
      setSelectedMeasurementId(mList[0].id);
    }

    if (comm.product_slug) {
      try {
        const opts = await commerceApi.getFormProductOptions(comm.product_slug);
        setFormOptions(opts);
        if (opts.patterns[0] && !selectedPatternId) {
          setSelectedPatternId(opts.patterns[0].id);
        }
        const firstFab = opts.fabrics.find((f) => f.eligible && f.available_meters_mm > 0);
        if (firstFab && !selectedFabricId) {
          setSelectedFabricId(firstFab.id);
        }
      } catch {
        setFormOptions(null);
      }
    }
  }, [commissionId, selectedFabricId, selectedMeasurementId, selectedPatternId]);

  useEffect(() => {
    let active = true;
    Promise.all([
      commerceApi.getBespokeCommissionDetail(commissionId),
      commerceApi.getConsents(),
      commerceApi.getMeasurements(),
    ])
      .then(async ([comm, cList, mList]) => {
        if (!active) return;
        setDetail(comm);
        setConsents(cList);
        setMeasurements(mList);
        if (mList.length > 0) {
          setSelectedMeasurementId(mList[0].id);
        }
        if (comm.product_slug) {
          try {
            const opts = await commerceApi.getFormProductOptions(comm.product_slug);
            if (!active) return;
            setFormOptions(opts);
            if (opts.patterns[0]) setSelectedPatternId(opts.patterns[0].id);
            const firstFab = opts.fabrics.find(
              (f) => f.eligible && f.available_meters_mm > 0
            );
            if (firstFab) setSelectedFabricId(firstFab.id);
          } catch {
            if (active) setFormOptions(null);
          }
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof Error ? err.message : "Unable to load bespoke commission."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [commissionId]);

  const activeRevision = useMemo(
    () =>
      detail?.revisions.find((r) => r.status === "AWAITING_CLIENT_APPROVAL") ?? null,
    [detail]
  );

  const hasStorageConsent = useMemo(
    () => consents.some((c) => c.consent_type === "MEASUREMENT_STORAGE" && c.granted),
    [consents]
  );
  const hasBespokeConsent = useMemo(
    () => consents.some((c) => c.consent_type === "BESPOKE_PRODUCTION" && c.granted),
    [consents]
  );

  const isApprovedForCheckout = Boolean(
    detail &&
      (detail.status === "CLIENT_APPROVED" || detail.status === "FINAL_CONFIG_PRICED") &&
      !detail.manufacturing_order
  );

  // Server-calculated price preview when commission is approved for final configuration
  useEffect(() => {
    let active = true;
    if (
      !isApprovedForCheckout ||
      !detail?.product_slug ||
      !selectedPatternId ||
      !selectedFabricId
    ) {
      return () => {
        active = false;
      };
    }
    commerceApi
      .previewFormConfiguration({
        product_slug: detail.product_slug,
        pattern_id: selectedPatternId,
        fabric_id: selectedFabricId,
        option_ids: selectedOptionIds,
        measurement_profile_id: selectedMeasurementId || undefined,
        commission_id: detail.id,
      })
      .then((res) => {
        if (!active) return;
        setPreview(res);
        setPreviewError(null);
      })
      .catch((err) => {
        if (!active) return;
        setPreviewError(
          err instanceof Error ? err.message : "Unable to calculate bespoke price."
        );
        setPreview(null);
      });
    return () => {
      active = false;
    };
  }, [
    isApprovedForCheckout,
    detail?.id,
    detail?.product_slug,
    selectedPatternId,
    selectedFabricId,
    selectedOptionIds,
    selectedMeasurementId,
  ]);

  const handleApproveRevision = async () => {
    if (!activeRevision || !approveChecked) return;
    setActionBusy(true);
    setActionError(null);
    setActionMsg(null);
    try {
      await commerceApi.approveCommissionRevision(commissionId, {
        pattern_revision_id: activeRevision.id,
        notes: approvalNotes,
      });
      setApproveChecked(false);
      setApprovalNotes("");
      setActionMsg(
        `Approved pattern revision v${activeRevision.revision_number}. Final configuration and checkout are now unlocked.`
      );
      await loadCommission();
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to approve pattern revision."
      );
    } finally {
      setActionBusy(false);
    }
  };

  const handleRequestRevision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!revisionRequestNotes.trim()) return;
    setActionBusy(true);
    setActionError(null);
    setActionMsg(null);
    try {
      await commerceApi.requestCommissionRevision(commissionId, revisionRequestNotes);
      setRevisionRequestNotes("");
      setActionMsg(
        "Revision request submitted. Your patternmaker will prepare the next revision."
      );
      await loadCommission();
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to request pattern revision."
      );
    } finally {
      setActionBusy(false);
    }
  };

  const handleAddApprovedToBag = async () => {
    if (!detail?.product_slug || !selectedPatternId || !selectedFabricId) return;
    setCheckoutBusy(true);
    setActionError(null);
    setPriceNotice(null);

    try {
      const cfg = await commerceApi.createFormConfiguration({
        product_slug: detail.product_slug,
        pattern_id: selectedPatternId,
        fabric_id: selectedFabricId,
        option_ids: selectedOptionIds,
        measurement_profile_id: selectedMeasurementId || undefined,
        commission_id: detail.id,
      });
      const added = await addConfiguredItem(cfg.id, 1);
      if (!added) {
        setActionError("Configuration created, but adding to bag failed.");
      } else {
        await loadCommission();
      }
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 409) {
        setPriceNotice(
          `${err.message} Server pricing has been refreshed below. Please review and confirm.`
        );
      } else {
        setActionError(
          err instanceof Error
            ? err.message
            : "Unable to create final bespoke configuration."
        );
      }
    } finally {
      setCheckoutBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="auren-container auren-page-py">
        <p className="text-xs uppercase tracking-[0.16em] text-[#888780]">
          Loading commission workspace...
        </p>
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="auren-container auren-page-py space-y-4">
        <p className="text-sm text-[#792F36]">{error || "Commission not found."}</p>
        <Link
          href="/account/commissions"
          className="inline-block border border-[#252522] px-4 py-2 text-xs uppercase tracking-[0.16em] text-[#111111]"
        >
          Back to Commissions
        </Link>
      </div>
    );
  }

  return (
    <div className="auren-container auren-page-py space-y-10">
      {/* Header */}
      <div className="border-b border-[#EAE8E2] pb-6">
        <nav
          aria-label="Breadcrumb"
          className="mb-4 text-[11px] uppercase tracking-[0.16em] text-[#888780]"
        >
          <Link href="/account" className="hover:text-[#111111]">
            Account
          </Link>
          <span className="mx-2">/</span>
          <Link href="/account/commissions" className="hover:text-[#111111]">
            Commissions
          </Link>
          <span className="mx-2">/</span>
          <span className="text-[#111111]">{detail.commission_number}</span>
        </nav>

        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              {detail.product_name || "Atelier Bespoke"}
            </p>
            <h1 className="mt-1 auren-h1 font-medium text-[#111111]">
              {detail.commission_number}
            </h1>
          </div>
          <span
            data-testid="commission-status-badge"
            className="border border-[#111111] bg-[#111111] px-3 py-1.5 text-[11px] uppercase tracking-[0.16em] text-[#F5F3EE]"
          >
            {detail.status.replace(/_/g, " ")}
          </span>
        </div>
      </div>

      {actionMsg && (
        <div className="flex items-start gap-2 border border-[#252522]/30 bg-[#EAE8E2]/50 p-4 text-xs text-[#111111]">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{actionMsg}</span>
        </div>
      )}
      {actionError && (
        <div className="flex items-start gap-2 border border-[#792F36]/40 bg-[#792F36]/10 p-4 text-xs text-[#792F36]">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{actionError}</span>
        </div>
      )}

      {/* Row 1: Consultation + Measurements/Consent */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="border border-[#252522]/20 p-6 space-y-3">
          <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
            Consultation &amp; Requirements
          </h2>
          <p className="text-xs text-[#888780]">
            Requested {formatShortDate(detail.created_at)}
            {detail.consultation_scheduled_at
              ? ` · Scheduled ${formatShortDate(detail.consultation_scheduled_at)}`
              : " · Consultation scheduling pending"}
          </p>
          <p className="whitespace-pre-line text-xs leading-relaxed text-[#252522]">
            {detail.consultation_notes || "No consultation notes recorded."}
          </p>
        </section>

        <section className="border border-[#252522]/20 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
              Measurements &amp; Consent Readiness
            </h2>
            <ShieldCheck className="h-4 w-4 text-[#252522]" />
          </div>

          <div className="space-y-2 text-xs">
            <p className="text-[#252522]">
              Storage Consent:{" "}
              <span className="font-medium text-[#111111]">
                {hasStorageConsent ? "Granted" : "Required"}
              </span>
            </p>
            <p className="text-[#252522]">
              Bespoke Production Consent:{" "}
              <span className="font-medium text-[#111111]">
                {hasBespokeConsent ? "Granted" : "Required before production"}
              </span>
            </p>
            <p className="text-[#252522]">
              Saved Encrypted Profiles:{" "}
              <span className="font-medium text-[#111111]">{measurements.length}</span>
            </p>
          </div>

          {(!hasStorageConsent || !hasBespokeConsent || measurements.length === 0) && (
            <Link
              href="/account/measurements"
              className="inline-block border border-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2]"
            >
              Manage Measurements &amp; Consent
            </Link>
          )}
        </section>
      </div>

      {/* Row 2: Pattern Revisions & Customer Approval */}
      <section className="space-y-6 border-t border-[#EAE8E2] pt-8">
        <h2 className="text-xs font-semibold uppercase tracking-[0.18em] text-[#111111]">
          Pattern Development &amp; Revisions
        </h2>

        {detail.revisions.length === 0 ? (
          <p className="border border-[#EAE8E2] bg-[#EAE8E2]/25 p-6 text-xs text-[#888780]">
            No pattern revisions have been published yet. Your patternmaker will upload
            Revision 1 following consultation and measurement validation.
          </p>
        ) : (
          <div className="space-y-4">
            {detail.revisions.map((rev) => {
              const isActive = rev.status === "AWAITING_CLIENT_APPROVAL";
              const isSuperseded = rev.status === "SUPERSEDED";
              return (
                <div
                  key={rev.id}
                  className={`border p-6 space-y-4 ${
                    isActive
                      ? "border-[#111111] bg-[#EAE8E2]/35"
                      : "border-[#252522]/15 bg-transparent"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <span className="text-sm font-medium text-[#111111]">
                        Revision v{rev.revision_number}
                      </span>
                      <span
                        className={`border px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] ${
                          isSuperseded
                            ? "border-[#252522]/20 text-[#888780] line-through"
                            : "border-[#252522]/30 text-[#111111]"
                        }`}
                      >
                        {rev.status.replace(/_/g, " ")}
                      </span>
                    </div>
                    <span className="text-[11px] text-[#888780]">
                      {formatShortDate(rev.created_at)}
                    </span>
                  </div>

                  <p className="text-xs leading-relaxed text-[#252522]">
                    {rev.pattern_notes}
                  </p>

                  {isSuperseded && (
                    <p className="text-[11px] text-[#888780]">
                      Superseded by a newer revision and cannot be approved.
                    </p>
                  )}

                  {isActive && (
                    <div className="grid grid-cols-1 gap-6 border-t border-[#252522]/15 pt-5 lg:grid-cols-2">
                      {/* Approve Active Revision */}
                      <div className="space-y-3">
                        <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-[#111111]">
                          Approve Active Revision
                        </h3>
                        <label className="flex items-start gap-2 text-xs text-[#111111]">
                          <input
                            type="checkbox"
                            checked={approveChecked}
                            onChange={(e) => setApproveChecked(e.target.checked)}
                            className="mt-0.5 h-4 w-4 accent-[#111111]"
                          />
                          <span>
                            I explicitly approve Revision v{rev.revision_number} for
                            final bespoke configuration and production.
                          </span>
                        </label>
                        <input
                          type="text"
                          value={approvalNotes}
                          onChange={(e) => setApprovalNotes(e.target.value)}
                          placeholder="Optional approval note..."
                          className="w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
                        />
                        <button
                          type="button"
                          disabled={!approveChecked || actionBusy}
                          onClick={handleApproveRevision}
                          className="border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.16em] text-[#F5F3EE] disabled:opacity-40"
                        >
                          Approve Revision v{rev.revision_number}
                        </button>
                      </div>

                      {/* Request Revision */}
                      <form onSubmit={handleRequestRevision} className="space-y-3">
                        <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-[#111111]">
                          Request Pattern Adjustment
                        </h3>
                        <textarea
                          rows={2}
                          required
                          value={revisionRequestNotes}
                          onChange={(e) => setRevisionRequestNotes(e.target.value)}
                          placeholder="Specify adjustment notes for the patternmaker..."
                          className="w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
                        />
                        <button
                          type="submit"
                          disabled={actionBusy}
                          className="border border-[#252522] px-5 py-2.5 text-xs uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2] disabled:opacity-40"
                        >
                          Request Revision
                        </button>
                      </form>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {/* Approval History */}
        {detail.approvals.length > 0 && (
          <div className="space-y-3 pt-2">
            <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
              Approval History
            </h3>
            <div className="divide-y divide-[#EAE8E2] border border-[#EAE8E2]">
              {detail.approvals.map((ap) => (
                <div
                  key={ap.id}
                  className="flex flex-wrap items-center justify-between gap-2 p-4 text-xs"
                >
                  <div>
                    <p className="font-medium text-[#111111]">
                      Approved {formatShortDate(ap.approved_at)}
                    </p>
                    {ap.notes && <p className="text-[#888780]">{ap.notes}</p>}
                  </div>
                  <span className="font-mono text-[10px] text-[#888780]">
                    {ap.approval_hash.slice(0, 16)}…
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Row 3: Final Configuration & Checkout / Manufacturing Order */}
      <section className="space-y-6 border-t border-[#EAE8E2] pt-8">
        <h2 className="text-xs font-semibold uppercase tracking-[0.18em] text-[#111111]">
          Final Configuration &amp; Production
        </h2>

        {detail.manufacturing_order ? (
          <div className="border border-[#111111] bg-[#EAE8E2]/35 p-6 space-y-2">
            <p className="text-[11px] uppercase tracking-[0.16em] text-[#888780]">
              Manufacturing Order Active
            </p>
            <p className="text-lg font-medium text-[#111111]">
              {detail.manufacturing_order.production_code}
            </p>
            <p className="text-xs text-[#252522]">
              Stage: {detail.manufacturing_order.status.replace(/_/g, " ")} · Updated{" "}
              {formatShortDate(detail.manufacturing_order.updated_at)}
            </p>
          </div>
        ) : !isApprovedForCheckout ? (
          <div className="flex items-start gap-3 border border-[#252522]/20 bg-[#EAE8E2]/35 p-6 text-xs text-[#252522]">
            <Lock className="mt-0.5 h-4 w-4 shrink-0" />
            <div>
              <p className="font-medium text-[#111111]">
                Checkout Locked Until Pattern Approval
              </p>
              <p className="mt-1 text-[#888780]">
                Atelier Bespoke orders cannot proceed to checkout until an active pattern
                revision has been explicitly approved by you above.
              </p>
            </div>
          </div>
        ) : !formOptions ? (
          <p className="text-xs text-[#888780]">
            Loading bespoke configuration options...
          </p>
        ) : (
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
            <div className="lg:col-span-7 space-y-6 border border-[#252522]/20 p-6">
              <div>
                <label className="block text-xs uppercase tracking-[0.14em] text-[#888780]">
                  Approved Pattern Block
                </label>
                <select
                  value={selectedPatternId}
                  onChange={(e) => setSelectedPatternId(e.target.value)}
                  className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
                >
                  {formOptions.patterns.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.garment_type} ({p.pattern_code} v{p.pattern_version})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs uppercase tracking-[0.14em] text-[#888780]">
                  Bespoke Cloth
                </label>
                <select
                  value={selectedFabricId}
                  onChange={(e) => setSelectedFabricId(e.target.value)}
                  className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
                >
                  {formOptions.fabrics.map((f) => (
                    <option
                      key={f.id}
                      value={f.id}
                      disabled={!f.eligible || f.available_meters_mm <= 0}
                    >
                      {f.name} ({f.composition}) —{" "}
                      {f.surcharge_paise > 0
                        ? `+${formatINR(f.surcharge_paise)}`
                        : "Included"}
                      {!f.eligible ? ` [Requires ${f.required_membership_tier}]` : ""}
                    </option>
                  ))}
                </select>
              </div>

              {formOptions.option_groups.map((grp) => (
                <div key={grp.id} className="space-y-2">
                  <p className="text-xs uppercase tracking-[0.14em] text-[#888780]">
                    {grp.name}
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {grp.options.map((opt) => {
                      const checked = selectedOptionIds.includes(opt.id);
                      return (
                        <button
                          key={opt.id}
                          type="button"
                          disabled={!opt.eligible}
                          onClick={() =>
                            setSelectedOptionIds((prev) =>
                              prev.includes(opt.id)
                                ? prev.filter((x) => x !== opt.id)
                                : [...prev, opt.id]
                            )
                          }
                          className={`border px-3 py-1.5 text-xs ${
                            !opt.eligible
                              ? "cursor-not-allowed border-[#252522]/10 opacity-50"
                              : checked
                                ? "border-[#111111] bg-[#111111] text-[#F5F3EE]"
                                : "border-[#252522]/25 text-[#111111]"
                          }`}
                        >
                          {opt.label}
                          {opt.surcharge_paise > 0
                            ? ` (+${formatINR(opt.surcharge_paise)})`
                            : ""}
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))}

              <div>
                <label className="block text-xs uppercase tracking-[0.14em] text-[#888780]">
                  Encrypted Measurement Profile
                </label>
                <select
                  value={selectedMeasurementId}
                  onChange={(e) => setSelectedMeasurementId(e.target.value)}
                  className="mt-1.5 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
                >
                  <option value="">Select measurement profile...</option>
                  {measurements.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.profile_label} (v{m.measurement_version})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="lg:col-span-5 space-y-5 border border-[#252522]/20 bg-[#EAE8E2]/35 p-6">
              <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
                Server Price Breakdown
              </h3>

              {previewError ? (
                <p className="text-xs text-[#792F36]">{previewError}</p>
              ) : preview ? (
                <dl className="space-y-2 text-xs">
                  <div className="flex justify-between">
                    <dt className="text-[#888780]">Base Service</dt>
                    <dd>{formatINR(preview.price_breakdown.base_product_price_paise)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#888780]">Fabric Surcharge</dt>
                    <dd>{formatINR(preview.price_breakdown.fabric_surcharge_paise)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#888780]">Construction &amp; Finishing</dt>
                    <dd>
                      {formatINR(
                        preview.price_breakdown.construction_and_finishing_paise
                      )}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#888780]">Personalisation</dt>
                    <dd>{formatINR(preview.price_breakdown.personalisation_paise)}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-[#888780]">Bespoke Development</dt>
                    <dd>
                      {formatINR(preview.price_breakdown.bespoke_development_paise)}
                    </dd>
                  </div>
                  <div className="flex justify-between border-t border-[#252522]/15 pt-2 text-sm font-medium text-[#111111]">
                    <dt>Total Unit Price</dt>
                    <dd>{formatINR(preview.computed_unit_price_paise)}</dd>
                  </div>
                </dl>
              ) : (
                <p className="text-xs text-[#888780]">
                  Calculating authoritative bespoke price...
                </p>
              )}

              {priceNotice && (
                <p className="border border-[#252522] bg-[#F5F3EE] p-3 text-xs text-[#111111]">
                  {priceNotice}
                </p>
              )}

              <button
                type="button"
                disabled={!selectedPatternId || !selectedFabricId || checkoutBusy}
                onClick={handleAddApprovedToBag}
                className="w-full border border-[#111111] bg-[#111111] px-5 py-3 text-xs uppercase tracking-[0.18em] text-[#F5F3EE] disabled:opacity-40"
              >
                {checkoutBusy
                  ? "Locking Configuration..."
                  : "Add Approved Bespoke Piece to Bag"}
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
