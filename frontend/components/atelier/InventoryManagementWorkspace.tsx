"use client";

import Link from "next/link";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { Lock, PackagePlus, Search, ShieldAlert } from "lucide-react";

import { ApiClientError, commerceApi } from "@/lib/api-client";
import { formatShortDate } from "@/lib/format";
import type {
  Customer,
  InventoryMovement,
  InventoryVariantRow,
} from "@/types/commerce";

const DEPARTMENT_OPTIONS = [
  { slug: "", label: "All Departments" },
  { slug: "clothing", label: "AUREN Clothing" },
  { slug: "footwear", label: "AUREN Footwear" },
  { slug: "accessories", label: "AUREN Accessories" },
  { slug: "form", label: "AUREN Form" },
  { slug: "rituals", label: "AUREN Rituals" },
];

export function InventoryManagementWorkspace() {
  const [actor, setActor] = useState<Customer | null>(null);
  const [variants, setVariants] = useState<InventoryVariantRow[]>([]);
  const [movements, setMovements] = useState<InventoryMovement[]>([]);
  const [totalVariants, setTotalVariants] = useState(0);
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("");
  const [stockFilter, setStockFilter] = useState<"" | "zero" | "in_stock">("");

  const [selectedVariant, setSelectedVariant] =
    useState<InventoryVariantRow | null>(null);
  const [receiveQty, setReceiveQty] = useState("10");
  const [receiveReason, setReceiveReason] = useState("");
  const [idemKey, setIdemKey] = useState("");
  const idemSeqRef = useRef(0);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{
    type: "success" | "error";
    message: string;
  } | null>(null);

  const loadInventory = useCallback(
    async (q: string, dept: string, sf: "" | "zero" | "in_stock") => {
      try {
        setError(null);
        const data = await commerceApi.listAdminInventory({
          q: q || undefined,
          department: dept || undefined,
          stock_filter: sf || undefined,
          limit: 300,
        });
        setVariants(data.variants);
        setMovements(data.movements);
        setTotalVariants(data.total_variants);
      } catch (err) {
        if (
          err instanceof ApiClientError &&
          (err.status === 401 || err.status === 403)
        ) {
          setDenied(true);
        } else {
          setError(
            err instanceof Error ? err.message : "Unable to load inventory."
          );
        }
      }
    },
    []
  );

  useEffect(() => {
    let active = true;
    commerceApi
      .getMe()
      .then(async (me) => {
        if (!active) return;
        setActor(me);
        if (me.role !== "CURATOR" && me.role !== "ADMIN") {
          setDenied(true);
          return;
        }
        await loadInventory("", "", "");
      })
      .catch((err) => {
        if (!active) return;
        if (
          err instanceof ApiClientError &&
          (err.status === 401 || err.status === 403)
        ) {
          setDenied(true);
        } else {
          setError("Authentication required to access inventory operations.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [loadInventory]);

  const openReceive = (row: InventoryVariantRow) => {
    setSelectedVariant(row);
    setReceiveQty("1");
    setReceiveReason("");
    idemSeqRef.current += 1;
    setIdemKey(`rcpt_${row.sku}_${idemSeqRef.current}`);
    setFeedback(null);
  };

  const handleReceiveSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedVariant) return;
    const qty = Number.parseInt(receiveQty, 10);
    if (!Number.isFinite(qty) || qty <= 0) {
      setFeedback({
        type: "error",
        message: "Quantity must be a positive whole number.",
      });
      return;
    }
    if (receiveReason.trim().length < 3) {
      setFeedback({
        type: "error",
        message: "Please provide a receipt reference or reason (min 3 characters).",
      });
      return;
    }

    setSubmitting(true);
    setFeedback(null);
    try {
      const res = await commerceApi.receiveAdminInventory({
        variant_id: selectedVariant.variant_id,
        quantity: qty,
        reason: receiveReason.trim(),
        idempotency_key: idemKey || undefined,
      });
      setFeedback({
        type: "success",
        message: `${res.idempotent_replay ? "Replayed" : "Recorded"} receipt for ${res.sku}: ${res.previous_stock_quantity} → ${res.resulting_stock_quantity} units (approval: ${res.approval_status}, state: ${res.availability_state}).`,
      });
      setSelectedVariant(null);
      await loadInventory(search, department, stockFilter);
    } catch (err) {
      setFeedback({
        type: "error",
        message:
          err instanceof Error ? err.message : "Failed to record stock receipt.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="auren-container auren-page-py text-sm text-[#888780]">
        Loading inventory operations…
      </div>
    );
  }

  if (denied || !actor) {
    return (
      <div className="auren-container auren-page-py max-w-xl">
        <div className="border border-[#EAE8E2] bg-[#F7F6F3] p-8">
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#792F36]">
            {actor ? <ShieldAlert className="h-4 w-4" /> : <Lock className="h-4 w-4" />}
            <span>Restricted Operations</span>
          </div>
          <h1 className="mt-3 text-xl font-medium text-[#111111]">
            Inventory Operations Access Required
          </h1>
          <p className="mt-2 text-sm text-[#252522]">
            {actor
              ? "Your account does not carry CURATOR or ADMIN inventory permissions."
              : "Please sign in with an authorised CURATOR or ADMIN account to manage stock receipts."}
          </p>
          <Link
            href="/account"
            className="mt-6 inline-block border border-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.14em] text-[#111111] hover:bg-[#111111] hover:text-[#F7F6F3]"
          >
            Go to Account
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="auren-container auren-page-py">
      <div className="border-b border-[#EAE8E2] pb-8">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          AUREN Operations · {actor.role}
        </p>
        <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
          Inventory & Stock Ledger
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-[#252522]">
          Receive verified stock by SKU into the append-only ledger. Receiving stock updates
          variant quantities without altering product approval or Coming Soon states.
        </p>
      </div>

      {error ? (
        <div className="mt-6 border border-[#792F36]/30 bg-[#792F36]/10 p-4 text-xs text-[#792F36]">
          {error}
        </div>
      ) : null}

      {feedback ? (
        <div
          role="status"
          className={`mt-6 border p-4 text-xs ${
            feedback.type === "success"
              ? "border-[#252522]/30 bg-[#EAE8E2]/60 text-[#111111]"
              : "border-[#792F36]/40 bg-[#792F36]/10 text-[#792F36]"
          }`}
        >
          {feedback.message}
        </div>
      ) : null}

      {selectedVariant ? (
        <form
          onSubmit={handleReceiveSubmit}
          className="mt-8 border border-[#252522]/25 bg-[#EAE8E2]/45 p-6"
        >
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#EAE8E2] pb-4">
            <div>
              <p className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                Receive Stock
              </p>
              <h2 className="mt-1 text-base font-medium text-[#111111]">
                {selectedVariant.product_name} — {selectedVariant.sku}
              </h2>
              <p className="mt-1 text-xs text-[#252522]">
                {selectedVariant.color_name} · Size {selectedVariant.size} · Current Stock:{" "}
                <strong>{selectedVariant.stock_quantity}</strong> · Approval:{" "}
                {selectedVariant.approval_status}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setSelectedVariant(null)}
              className="border border-[#252522]/30 px-3 py-1.5 text-[11px] uppercase tracking-[0.14em] text-[#252522] hover:border-[#111111]"
            >
              Cancel
            </button>
          </div>

          <div className="mt-5 grid gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-[11px] uppercase tracking-[0.14em] text-[#252522]">
                Quantity Received
              </label>
              <input
                type="number"
                min={1}
                max={100000}
                required
                value={receiveQty}
                onChange={(e) => {
                  setReceiveQty(e.target.value);
                  idemSeqRef.current += 1;
                  setIdemKey(`rcpt_${selectedVariant.sku}_${idemSeqRef.current}`);
                }}
                className="mt-1.5 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-[11px] uppercase tracking-[0.14em] text-[#252522]">
                Receipt Reference / Reason
              </label>
              <input
                type="text"
                required
                minLength={3}
                maxLength={500}
                placeholder="e.g. PO-2026-0412 confirmed supplier delivery"
                value={receiveReason}
                onChange={(e) => setReceiveReason(e.target.value)}
                className="mt-1.5 w-full border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
              />
            </div>
          </div>

          <div className="mt-5 flex items-center justify-end gap-3">
            <button
              type="submit"
              disabled={submitting}
              className="border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.14em] text-[#F7F6F3] hover:bg-[#252522] disabled:opacity-50"
            >
              {submitting ? "Recording…" : "Confirm Stock Receipt"}
            </button>
          </div>
        </form>
      ) : null}

      <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 flex-wrap items-center gap-3">
          <div className="relative min-w-[240px] flex-1 max-w-md">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#888780]" />
            <input
              type="search"
              placeholder="Search product, slug, or SKU…"
              value={search}
              onChange={(e) => {
                const v = e.target.value;
                setSearch(v);
                loadInventory(v, department, stockFilter);
              }}
              className="w-full border border-[#252522]/25 bg-[#F7F6F3] py-2 pl-9 pr-3 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
            />
          </div>
          <select
            value={department}
            onChange={(e) => {
              const d = e.target.value;
              setDepartment(d);
              loadInventory(search, d, stockFilter);
            }}
            className="border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs uppercase tracking-[0.12em] text-[#252522]"
          >
            {DEPARTMENT_OPTIONS.map((opt) => (
              <option key={opt.slug} value={opt.slug}>
                {opt.label}
              </option>
            ))}
          </select>
          <select
            value={stockFilter}
            onChange={(e) => {
              const sf = e.target.value as "" | "zero" | "in_stock";
              setStockFilter(sf);
              loadInventory(search, department, sf);
            }}
            className="border border-[#252522]/25 bg-[#F7F6F3] px-3 py-2 text-xs uppercase tracking-[0.12em] text-[#252522]"
          >
            <option value="">All Stock States</option>
            <option value="zero">Zero Stock</option>
            <option value="in_stock">In Stock</option>
          </select>
        </div>
        <span className="text-xs uppercase tracking-[0.14em] text-[#888780]">
          {variants.length} of {totalVariants} Variants
        </span>
      </div>

      <div className="mt-6 overflow-x-auto border border-[#EAE8E2]">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#EAE8E2] bg-[#EAE8E2]/50 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
            <tr>
              <th className="px-4 py-3 font-medium">Product</th>
              <th className="px-4 py-3 font-medium">SKU</th>
              <th className="px-4 py-3 font-medium">Department</th>
              <th className="px-4 py-3 font-medium">Variant</th>
              <th className="px-4 py-3 font-medium text-right">Stock</th>
              <th className="px-4 py-3 font-medium">Commercial State</th>
              <th className="px-4 py-3 font-medium text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#EAE8E2]">
            {variants.map((row) => (
              <tr key={row.variant_id} className="hover:bg-[#EAE8E2]/25">
                <td className="px-4 py-3 font-medium text-[#111111]">
                  {row.product_name}
                </td>
                <td className="px-4 py-3 font-mono text-[11px] text-[#252522]">
                  {row.sku}
                </td>
                <td className="px-4 py-3 text-[#888780]">{row.department_name}</td>
                <td className="px-4 py-3 text-[#252522]">
                  {row.color_name} · {row.size}
                </td>
                <td className="px-4 py-3 text-right font-medium text-[#111111]">
                  {row.stock_quantity}
                </td>
                <td className="px-4 py-3 text-[11px] text-[#252522]">
                  {row.is_purchasable ? "Ready to Ship" : row.approval_status}
                </td>
                <td className="px-4 py-3 text-right">
                  <button
                    type="button"
                    onClick={() => openReceive(row)}
                    className="inline-flex items-center gap-1.5 border border-[#252522]/30 px-2.5 py-1 text-[10px] uppercase tracking-[0.14em] text-[#111111] hover:border-[#111111]"
                  >
                    <PackagePlus className="h-3 w-3" />
                    Receive
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <section className="mt-12">
        <h2 className="text-base font-medium text-[#111111]">
          Recent Stock Movement Ledger
        </h2>
        <p className="mt-1 text-xs text-[#888780]">
          Append-only audit trail of inventory receipts and adjustments.
        </p>
        {movements.length === 0 ? (
          <div className="mt-4 border border-[#EAE8E2] p-6 text-xs text-[#888780]">
            No inventory movements recorded yet.
          </div>
        ) : (
          <div className="mt-4 overflow-x-auto border border-[#EAE8E2]">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#EAE8E2] bg-[#EAE8E2]/50 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
                <tr>
                  <th className="px-4 py-3 font-medium">Date</th>
                  <th className="px-4 py-3 font-medium">SKU</th>
                  <th className="px-4 py-3 font-medium">Type</th>
                  <th className="px-4 py-3 font-medium text-right">Change</th>
                  <th className="px-4 py-3 font-medium text-right">Prev → New</th>
                  <th className="px-4 py-3 font-medium">Reason</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAE8E2]">
                {movements.map((m) => (
                  <tr key={m.id}>
                    <td className="px-4 py-3 text-[#888780]">
                      {formatShortDate(m.created_at)}
                    </td>
                    <td className="px-4 py-3 font-mono text-[11px] text-[#111111]">
                      {m.sku}
                    </td>
                    <td className="px-4 py-3 text-[#252522]">{m.movement_type}</td>
                    <td className="px-4 py-3 text-right font-medium text-[#111111]">
                      +{m.quantity_change}
                    </td>
                    <td className="px-4 py-3 text-right text-[#252522]">
                      {m.previous_stock_quantity} → {m.resulting_stock_quantity}
                    </td>
                    <td className="px-4 py-3 text-[#252522]">{m.reason}</td>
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
