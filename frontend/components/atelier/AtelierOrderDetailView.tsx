"use client";

import Link from "next/link";
import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AlertCircle, CheckCircle2, Lock, ShieldCheck } from "lucide-react";

import { ApiClientError, commerceApi } from "@/lib/api-client";
import { formatShortDate } from "@/lib/format";
import type { AtelierManufacturingDetail, Customer } from "@/types/commerce";

interface AtelierOrderDetailViewProps {
  productionCode: string;
}

const ALLOWED_STAFF_TRANSITIONS: Record<string, string[]> = {
  ORDER_ACCEPTED: ["MEASUREMENT_VALIDATION", "MATERIAL_ALLOCATION", "ON_HOLD"],
  MEASUREMENT_VALIDATION: ["MATERIAL_ALLOCATION", "ON_HOLD"],
  MATERIAL_ALLOCATION: ["IN_PRODUCTION", "ON_HOLD"],
  IN_PRODUCTION: ["QUALITY_INSPECTION", "ON_HOLD"],
  QUALITY_INSPECTION: ["READY_FOR_DISPATCH", "IN_PRODUCTION", "ON_HOLD"],
  READY_FOR_DISPATCH: ["COMPLETED"],
};

export function AtelierOrderDetailView({
  productionCode,
}: AtelierOrderDetailViewProps) {
  const [actor, setActor] = useState<Customer | null>(null);
  const [detail, setDetail] = useState<AtelierManufacturingDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [deniedMsg, setDeniedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Stage transition form
  const [targetStage, setTargetStage] = useState("");
  const [stageReason, setStageReason] = useState("");
  const [stageBusy, setStageBusy] = useState(false);

  // Internal notes form
  const [noteInput, setNoteInput] = useState("");
  const [noteBusy, setNoteBusy] = useState(false);

  // Admin assignment & measurement grant controls
  const [assignStaffId, setAssignStaffId] = useState("");
  const [assignReason, setAssignReason] = useState("Atelier allocation");
  const [grantHours, setGrantHours] = useState(24);
  const [adminBusy, setAdminBusy] = useState(false);

  // Restricted measurements (strictly on-demand, in-memory only)
  const [decryptedMeasurements, setDecryptedMeasurements] = useState<
    Record<string, number> | null
  >(null);
  const [measBusy, setMeasBusy] = useState(false);
  const [measError, setMeasError] = useState<string | null>(null);

  const refreshDetail = useCallback(async () => {
    const data = await commerceApi.getAtelierOrderDetail(productionCode);
    setDetail(data);
    if (data.assigned_atelier_id) {
      setAssignStaffId(data.assigned_atelier_id);
    } else if (data.staff_candidates[0]) {
      setAssignStaffId(data.staff_candidates[0].id);
    }
  }, [productionCode]);

  useEffect(() => {
    let active = true;
    Promise.all([
      commerceApi.getMe(),
      commerceApi.getAtelierOrderDetail(productionCode),
    ])
      .then(([me, data]) => {
        if (!active) return;
        setActor(me);
        setDetail(data);
        if (data.assigned_atelier_id) {
          setAssignStaffId(data.assigned_atelier_id);
        } else if (data.staff_candidates[0]) {
          setAssignStaffId(data.staff_candidates[0].id);
        }
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiClientError && (err.status === 401 || err.status === 403)) {
          setDeniedMsg(err.message);
        } else {
          setError(
            err instanceof Error ? err.message : "Unable to load manufacturing order."
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [productionCode]);

  const validNextStages = useMemo(() => {
    if (!detail || !actor) return [];
    if (detail.status === "COMPLETED" || detail.status === "CANCELLED") return [];
    if (actor.role === "ADMIN") {
      if (detail.status === "ON_HOLD") {
        return ["MATERIAL_ALLOCATION", "IN_PRODUCTION", "CANCELLED"];
      }
      return [
        ...(ALLOWED_STAFF_TRANSITIONS[detail.status] ?? []),
        "CANCELLED",
      ];
    }
    return ALLOWED_STAFF_TRANSITIONS[detail.status] ?? [];
  }, [actor, detail]);

  const handleStageTransition = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetStage) return;
    if (targetStage === "ON_HOLD" && !stageReason.trim()) {
      setError("Please record a reason when placing production ON HOLD (blocked).");
      return;
    }
    setStageBusy(true);
    setError(null);
    setStatusMsg(null);
    try {
      await commerceApi.transitionManufacturingStage(productionCode, {
        to_status: targetStage,
        reason: stageReason.trim() || `Transitioned to ${targetStage}`,
      });
      setTargetStage("");
      setStageReason("");
      setStatusMsg(`Stage updated to ${targetStage.replace(/_/g, " ")}.`);
      await refreshDetail();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Stage transition failed.");
    } finally {
      setStageBusy(false);
    }
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteInput.trim()) return;
    setNoteBusy(true);
    setError(null);
    try {
      const updated = await commerceApi.addAtelierOrderNote(
        productionCode,
        noteInput
      );
      setDetail(updated);
      setNoteInput("");
      setStatusMsg("Internal production note recorded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save note.");
    } finally {
      setNoteBusy(false);
    }
  };

  const handleAssignStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignStaffId) return;
    setAdminBusy(true);
    setError(null);
    setStatusMsg(null);
    try {
      await commerceApi.assignManufacturingStaff(productionCode, {
        staff_id: assignStaffId,
        reason: assignReason.trim() || "Manager assignment",
      });
      setStatusMsg("Assignment updated and logged in AssignmentAuditLog.");
      await refreshDetail();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Assignment failed.");
    } finally {
      setAdminBusy(false);
    }
  };

  const handleReleaseAssignment = async () => {
    setAdminBusy(true);
    setError(null);
    try {
      await commerceApi.releaseAtelierAssignment(productionCode);
      setStatusMsg("Assignment released.");
      await refreshDetail();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to release assignment.");
    } finally {
      setAdminBusy(false);
    }
  };

  const handleGrantMeasurement = async () => {
    if (!detail?.assigned_atelier_id) return;
    setAdminBusy(true);
    setError(null);
    try {
      const res = await commerceApi.grantMeasurementAccess(productionCode, {
        staff_id: detail.assigned_atelier_id,
        expires_hours: grantHours,
      });
      setStatusMsg(`Measurement grant issued (expires ${formatShortDate(res.expires_at)}).`);
      await refreshDetail();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to issue measurement grant.");
    } finally {
      setAdminBusy(false);
    }
  };

  const handleReadMeasurements = async () => {
    setMeasBusy(true);
    setMeasError(null);
    try {
      const res = await commerceApi.readOrderMeasurements(productionCode);
      setDecryptedMeasurements(res.measurements);
    } catch (err) {
      setMeasError(
        err instanceof Error ? err.message : "Measurement access denied."
      );
      setDecryptedMeasurements(null);
    } finally {
      setMeasBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="auren-container auren-page-py">
        <p className="text-xs uppercase tracking-[0.16em] text-[#888780]">
          Loading manufacturing order...
        </p>
      </div>
    );
  }

  if (deniedMsg) {
    return (
      <div className="auren-container auren-page-py">
        <div className="max-w-lg border border-[#792F36]/40 bg-[#EAE8E2]/40 p-8 space-y-4">
          <div className="flex items-center gap-2 text-[#792F36]">
            <Lock className="h-5 w-5" />
            <h1 className="text-lg font-medium text-[#111111]">Access Denied</h1>
          </div>
          <p className="text-xs text-[#252522]">{deniedMsg}</p>
          <Link
            href="/atelier/workspace"
            className="inline-block border border-[#111111] px-4 py-2 text-xs uppercase tracking-[0.16em] text-[#111111]"
          >
            Back to Workspace
          </Link>
        </div>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="auren-container auren-page-py space-y-4">
        <p className="text-sm text-[#792F36]">{error || "Order not found."}</p>
        <Link
          href="/atelier/workspace"
          className="inline-block border border-[#111111] px-4 py-2 text-xs uppercase tracking-[0.16em] text-[#111111]"
        >
          Back to Workspace
        </Link>
      </div>
    );
  }

  const isManager = actor?.role === "ADMIN";
  const isBlocked = detail.status === "ON_HOLD";

  return (
    <div className="auren-container auren-page-py space-y-10">
      {/* Header */}
      <div className="border-b border-[#EAE8E2] pb-6">
        <nav
          aria-label="Breadcrumb"
          className="mb-4 text-[11px] uppercase tracking-[0.16em] text-[#888780]"
        >
          <Link href="/atelier/workspace" className="hover:text-[#111111]">
            Atelier Workspace
          </Link>
          <span className="mx-2">/</span>
          <span className="text-[#111111]">{detail.production_code}</span>
        </nav>

        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              {detail.product_name} · Order {detail.order_number}
              {detail.commission_number ? ` · ${detail.commission_number}` : ""}
            </p>
            <h1 className="mt-1 font-mono text-2xl font-medium text-[#111111]">
              {detail.production_code}
            </h1>
          </div>
          <span
            data-testid="atelier-order-status"
            className={`border px-3 py-1.5 text-[11px] uppercase tracking-[0.16em] ${
              isBlocked
                ? "border-[#792F36] bg-[#792F36] text-[#F5F3EE]"
                : "border-[#111111] bg-[#111111] text-[#F5F3EE]"
            }`}
          >
            {isBlocked ? "BLOCKED · ON HOLD" : detail.status.replace(/_/g, " ")}
          </span>
        </div>
      </div>

      {statusMsg && (
        <div className="flex items-start gap-2 border border-[#252522]/30 bg-[#EAE8E2]/50 p-4 text-xs text-[#111111]">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{statusMsg}</span>
        </div>
      )}
      {error && (
        <div className="flex items-start gap-2 border border-[#792F36]/40 bg-[#792F36]/10 p-4 text-xs text-[#792F36]">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Row 1: Spec & Assignment */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="border border-[#252522]/20 p-6 space-y-3 text-xs">
          <h2 className="font-semibold uppercase tracking-[0.16em] text-[#111111]">
            Garment &amp; Material Specification
          </h2>
          <p className="text-[#252522]">Variant: {detail.variant_label}</p>
          <p className="text-[#252522]">
            Fulfilment: {detail.fulfillment_mode.replace(/_/g, " ")}
          </p>
          <p className="text-[#252522]">
            Fabric Reserved: {(detail.fabric_reserved_mm / 1000).toFixed(2)} m (
            {detail.fabric_consumed ? "Consumed" : "Reserved"})
          </p>
          {detail.approved_revision_number && (
            <p className="text-[#252522]">
              Approved Pattern Revision: v{detail.approved_revision_number}
            </p>
          )}
        </section>

        <section className="border border-[#252522]/20 p-6 space-y-4 text-xs">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold uppercase tracking-[0.16em] text-[#111111]">
              Assignment Control
            </h2>
            {detail.assigned_atelier_id && (
              <button
                type="button"
                disabled={adminBusy}
                onClick={handleReleaseAssignment}
                className="border border-[#252522]/35 px-3 py-1 text-[10px] uppercase tracking-[0.14em] text-[#252522] hover:border-[#111111]"
              >
                Release Assignment
              </button>
            )}
          </div>

          {isManager ? (
            <form onSubmit={handleAssignStaff} className="space-y-3">
              <select
                value={assignStaffId}
                onChange={(e) => setAssignStaffId(e.target.value)}
                className="w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
              >
                {detail.staff_candidates.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.first_name} {s.last_name} ({s.role})
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={assignReason}
                onChange={(e) => setAssignReason(e.target.value)}
                placeholder="Assignment reason..."
                className="w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
              />
              <button
                type="submit"
                disabled={adminBusy || !assignStaffId}
                className="border border-[#111111] bg-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#F5F3EE] disabled:opacity-40"
              >
                Assign / Reassign
              </button>
            </form>
          ) : (
            <p className="text-[#252522]">
              {detail.assigned_atelier_id
                ? "Assigned to your atelier queue."
                : "Unassigned."}
            </p>
          )}
        </section>
      </div>

      {/* Row 2: Stage Progression & Restricted Measurements */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="border border-[#252522]/20 p-6 space-y-4">
          <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
            Stage Progression
          </h2>
          {validNextStages.length === 0 ? (
            <p className="text-xs text-[#888780]">
              No further transitions available in status {detail.status}.
            </p>
          ) : (
            <form onSubmit={handleStageTransition} className="space-y-3">
              <select
                value={targetStage}
                onChange={(e) => setTargetStage(e.target.value)}
                className="w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
              >
                <option value="">Select next manufacturing stage...</option>
                {validNextStages.map((st) => (
                  <option key={st} value={st}>
                    {st === "ON_HOLD" ? "ON HOLD (Flag Blocked)" : st.replace(/_/g, " ")}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={stageReason}
                onChange={(e) => setStageReason(e.target.value)}
                placeholder="Operational reason / stage note..."
                className="w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
              />
              <button
                type="submit"
                disabled={!targetStage || stageBusy}
                className="border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.16em] text-[#F5F3EE] disabled:opacity-40"
              >
                {stageBusy ? "Updating Stage..." : "Advance / Update Stage"}
              </button>
            </form>
          )}
        </section>

        <section className="border border-[#252522]/20 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
              Restricted Measurement Snapshot
            </h2>
            <ShieldCheck className="h-4 w-4 text-[#252522]" />
          </div>

          <p className="text-xs text-[#888780]">
            Snapshot:{" "}
            {detail.has_measurement_snapshot ? "Encrypted Snapshot Present" : "None"} ·
            Grant:{" "}
            {detail.has_active_measurement_grant ? "Active Grant" : "No Active Grant"}
          </p>

          {isManager && detail.assigned_atelier_id && detail.has_measurement_snapshot && (
            <div className="flex flex-wrap items-center gap-2 border-t border-[#EAE8E2] pt-3">
              <input
                type="number"
                min={1}
                max={720}
                value={grantHours}
                onChange={(e) => setGrantHours(Number(e.target.value))}
                className="w-20 border border-[#252522]/25 bg-transparent px-2 py-1.5 text-xs"
              />
              <span className="text-xs text-[#888780]">hrs</span>
              <button
                type="button"
                disabled={adminBusy}
                onClick={handleGrantMeasurement}
                className="border border-[#252522] px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#111111]"
              >
                Issue Staff Grant
              </button>
            </div>
          )}

          {actor?.role === "ATELIER_STAFF" && detail.has_measurement_snapshot && (
            <button
              type="button"
              disabled={measBusy}
              onClick={handleReadMeasurements}
              className="border border-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2] disabled:opacity-40"
            >
              {measBusy ? "Decrypting..." : "Access Encrypted Measurements (Logged)"}
            </button>
          )}

          {measError && <p className="text-xs text-[#792F36]">{measError}</p>}

          {decryptedMeasurements && (
            <dl className="grid grid-cols-2 gap-3 border-t border-[#EAE8E2] pt-3 text-xs">
              {Object.entries(decryptedMeasurements).map(([k, v]) => (
                <div key={k}>
                  <dt className="text-[#888780]">{k}</dt>
                  <dd className="font-medium text-[#111111]">{v} cm</dd>
                </div>
              ))}
            </dl>
          )}
        </section>
      </div>

      {/* Row 3: Internal Notes & Stage/Assignment Timelines */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="border border-[#252522]/20 p-6 space-y-4">
          <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
            Internal Production Notes (Staff Only)
          </h2>
          <pre className="whitespace-pre-wrap border border-[#EAE8E2] bg-[#F7F6F3] p-3 font-sans text-xs text-[#252522]">
            {detail.instructions_text || "No internal production notes recorded yet."}
          </pre>
          <form onSubmit={handleAddNote} className="space-y-3">
            <textarea
              rows={2}
              required
              value={noteInput}
              onChange={(e) => setNoteInput(e.target.value)}
              placeholder="Add internal atelier instruction or craft note..."
              className="w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            />
            <button
              type="submit"
              disabled={noteBusy}
              className="border border-[#111111] px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2]"
            >
              {noteBusy ? "Saving..." : "Record Internal Note"}
            </button>
          </form>
        </section>

        <section className="border border-[#252522]/20 p-6 space-y-4">
          <h2 className="text-xs font-semibold uppercase tracking-[0.16em] text-[#111111]">
            Stage &amp; Assignment Audit History
          </h2>
          <div className="space-y-2 max-h-64 overflow-y-auto text-xs">
            {detail.stage_logs.map((log) => (
              <div key={log.id} className="border-b border-[#EAE8E2] pb-2">
                <p className="font-medium text-[#111111]">
                  {log.from_status ? `${log.from_status} → ` : ""}
                  {log.to_status} ({log.actor_role})
                </p>
                <p className="text-[#888780]">
                  {log.reason} · {formatShortDate(log.created_at)}
                </p>
              </div>
            ))}
            {detail.assignment_logs.map((alog) => (
              <div key={alog.id} className="border-b border-[#EAE8E2] pb-2">
                <p className="font-medium text-[#252522]">
                  Assignment: {alog.previous_staff_id ? "Reassigned" : "Assigned"} →{" "}
                  {alog.new_staff_id || "Released"}
                </p>
                <p className="text-[#888780]">
                  {alog.reason} · {formatShortDate(alog.created_at)}
                </p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
