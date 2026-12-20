"use client";

import Link from "next/link";
import React, { useCallback, useEffect, useState } from "react";
import { ArrowRight, Lock, Search, ShieldAlert } from "lucide-react";

import { ApiClientError, commerceApi } from "@/lib/api-client";
import { formatShortDate } from "@/lib/format";
import type { AtelierManufacturingSummary, Customer } from "@/types/commerce";

const STATUS_OPTIONS = [
  "",
  "ORDER_ACCEPTED",
  "MEASUREMENT_VALIDATION",
  "MATERIAL_ALLOCATION",
  "IN_PRODUCTION",
  "QUALITY_INSPECTION",
  "READY_FOR_DISPATCH",
  "ON_HOLD",
  "COMPLETED",
  "CANCELLED",
];

export function AtelierWorkspaceDashboard() {
  const [actor, setActor] = useState<Customer | null>(null);
  const [orders, setOrders] = useState<AtelierManufacturingSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState("");
  const [assignedFilter, setAssignedFilter] = useState("");
  const [search, setSearch] = useState("");

  const loadOrders = useCallback(
    async (sFilter: string, aFilter: string, q: string) => {
      try {
        setError(null);
        const list = await commerceApi.listAtelierOrders({
          status_filter: sFilter || undefined,
          assigned_filter: aFilter || undefined,
          search: q || undefined,
        });
        setOrders(list);
      } catch (err) {
        if (err instanceof ApiClientError && (err.status === 401 || err.status === 403)) {
          setDenied(true);
        } else {
          setError(
            err instanceof Error ? err.message : "Unable to load manufacturing queue."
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
        if (me.role !== "ATELIER_STAFF" && me.role !== "ADMIN") {
          setDenied(true);
          return;
        }
        const list = await commerceApi.listAtelierOrders({});
        if (active) setOrders(list);
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiClientError && (err.status === 401 || err.status === 403)) {
          setDenied(true);
        } else {
          setDenied(true);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleFilterSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await loadOrders(statusFilter, assignedFilter, search);
  };

  if (loading) {
    return (
      <div className="auren-container auren-page-py">
        <p className="text-xs uppercase tracking-[0.16em] text-[#888780]">
          Loading Atelier Workspace...
        </p>
      </div>
    );
  }

  if (denied) {
    return (
      <div className="auren-container auren-page-py">
        <div className="max-w-lg border border-[#792F36]/40 bg-[#EAE8E2]/40 p-8 space-y-4">
          <div className="flex items-center gap-2 text-[#792F36]">
            {actor ? <ShieldAlert className="h-5 w-5" /> : <Lock className="h-5 w-5" />}
            <h1 className="text-lg font-medium text-[#111111]">
              {actor ? "Atelier Staff Access Required" : "Staff Sign In Required"}
            </h1>
          </div>
          <p className="text-xs leading-relaxed text-[#252522]">
            {actor
              ? `Your account (${actor.email}) does not have ATELIER_STAFF or ADMIN permissions to access internal manufacturing operations.`
              : "Sign in with an authorised ATELIER_STAFF or ADMIN account to access the Atelier Workspace."}
          </p>
          <div className="flex flex-wrap gap-3">
            <Link
              href="/account"
              className="border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.16em] text-[#F5F3EE]"
            >
              {actor ? "Return to Account" : "Sign In"}
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const isManager = actor?.role === "ADMIN";

  return (
    <div className="auren-container auren-page-py space-y-8">
      <div className="border-b border-[#EAE8E2] pb-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              Internal Operations · {isManager ? "Atelier Manager" : "Atelier Craftsperson"}
            </p>
            <h1 className="mt-1 auren-h1 font-medium text-[#111111]">
              Atelier Manufacturing Workspace
            </h1>
          </div>
          <span className="border border-[#252522]/25 px-3 py-1.5 text-[11px] uppercase tracking-[0.16em] text-[#252522]">
            {orders.length} {orders.length === 1 ? "Order" : "Orders"}
          </span>
        </div>
      </div>

      {/* Filters */}
      <form
        onSubmit={handleFilterSubmit}
        className="grid grid-cols-1 gap-4 border border-[#252522]/15 bg-[#F7F6F3] p-5 sm:grid-cols-12"
      >
        <div className="sm:col-span-5">
          <label htmlFor="atelier-search" className="block text-[11px] uppercase tracking-[0.14em] text-[#888780]">
            Search Production / Order / Commission
          </label>
          <div className="relative mt-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-[#888780]" />
            <input
              id="atelier-search"
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="MFG-2026-... or AUR-2026-..."
              className="w-full border border-[#252522]/25 bg-transparent py-2 pl-8 pr-3 text-xs text-[#111111] focus:border-[#111111] focus:outline-none"
            />
          </div>
        </div>

        <div className="sm:col-span-3">
          <label htmlFor="atelier-status" className="block text-[11px] uppercase tracking-[0.14em] text-[#888780]">
            Stage
          </label>
          <select
            id="atelier-status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
          >
            {STATUS_OPTIONS.map((st) => (
              <option key={st || "ALL"} value={st}>
                {st ? st.replace(/_/g, " ") : "All Stages"}
              </option>
            ))}
          </select>
        </div>

        {isManager && (
          <div className="sm:col-span-2">
            <label htmlFor="atelier-assigned" className="block text-[11px] uppercase tracking-[0.14em] text-[#888780]">
              Assignment
            </label>
            <select
              id="atelier-assigned"
              value={assignedFilter}
              onChange={(e) => setAssignedFilter(e.target.value)}
              className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
            >
              <option value="">All</option>
              <option value="assigned">Assigned</option>
              <option value="unassigned">Unassigned</option>
            </select>
          </div>
        )}

        <div className={`flex items-end ${isManager ? "sm:col-span-2" : "sm:col-span-4"}`}>
          <button
            type="submit"
            className="w-full border border-[#111111] bg-[#111111] px-4 py-2 text-xs uppercase tracking-[0.16em] text-[#F5F3EE]"
          >
            Apply
          </button>
        </div>
      </form>

      {error && <p className="text-xs text-[#792F36]">{error}</p>}

      {orders.length === 0 ? (
        <div className="border border-[#EAE8E2] bg-[#EAE8E2]/25 p-10 text-center text-xs text-[#888780]">
          No manufacturing orders match the current assignment and filter scope.
        </div>
      ) : (
        <div className="space-y-3">
          {orders.map((ord) => {
            const isBlocked = ord.status === "ON_HOLD";
            return (
              <Link
                key={ord.id}
                href={`/atelier/workspace/${ord.production_code}`}
                className="flex flex-col justify-between gap-4 border border-[#252522]/20 p-5 transition-colors hover:border-[#111111] sm:flex-row sm:items-center"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-[#111111]">
                      {ord.production_code}
                    </span>
                    <span
                      className={`border px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] ${
                        isBlocked
                          ? "border-[#792F36] bg-[#792F36]/10 text-[#792F36]"
                          : "border-[#252522]/25 text-[#111111]"
                      }`}
                    >
                      {isBlocked ? "BLOCKED · ON HOLD" : ord.status.replace(/_/g, " ")}
                    </span>
                    <span className="border border-[#EAE8E2] px-2 py-0.5 text-[10px] uppercase tracking-[0.14em] text-[#888780]">
                      {ord.has_measurement_snapshot ? "Snapshot Ready" : "No Snapshot"}
                    </span>
                  </div>
                  <p className="text-xs text-[#252522]">
                    {ord.product_name} · Order {ord.order_number}
                    {ord.commission_number ? ` · ${ord.commission_number}` : ""}
                  </p>
                  <p className="text-[11px] text-[#888780]">
                    {ord.fulfillment_mode.replace(/_/g, " ")} ·{" "}
                    {ord.assigned_atelier_id ? "Assigned" : "Unassigned"} · Updated{" "}
                    {formatShortDate(ord.updated_at)}
                  </p>
                </div>

                <span className="inline-flex items-center gap-1.5 text-xs uppercase tracking-[0.16em] text-[#111111]">
                  <span>Inspect</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </span>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
