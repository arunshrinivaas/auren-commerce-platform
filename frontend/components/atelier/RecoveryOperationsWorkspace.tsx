"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";
import { Lock, RefreshCw, ShieldAlert } from "lucide-react";

import { ApiClientError, commerceApi } from "@/lib/api-client";
import { formatShortDate } from "@/lib/format";
import type {
  AdminRecoveryStatusResponse,
  Customer,
} from "@/types/commerce";

const ALLOWED_ROLES = new Set(["ADMIN", "CURATOR", "ATELIER_STAFF"]);

export function RecoveryOperationsWorkspace() {
  const [actor, setActor] = useState<Customer | null>(null);
  const [data, setData] = useState<AdminRecoveryStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [denied, setDenied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadStatus = async () => {
    try {
      setError(null);
      const res = await commerceApi.getAdminRecoveryStatus();
      setData(res);
    } catch (err) {
      if (
        err instanceof ApiClientError &&
        (err.status === 401 || err.status === 403)
      ) {
        setDenied(true);
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load RECON recovery status."
        );
      }
    }
  };

  useEffect(() => {
    let active = true;
    commerceApi
      .getMe()
      .then(async (me) => {
        if (!active) return;
        setActor(me);
        if (!me.role || !ALLOWED_ROLES.has(me.role)) {
          setDenied(true);
          return;
        }
        await loadStatus();
      })
      .catch(() => {
        if (active) setDenied(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="auren-container auren-page-py text-sm text-[#888780]">
        Loading AUREN × RECON operational status…
      </div>
    );
  }

  if (denied || !actor) {
    return (
      <div className="auren-container auren-page-py max-w-xl">
        <div className="border border-[#EAE8E2] bg-[#F7F6F3] p-8">
          <div className="flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-[#792F36]">
            {actor ? (
              <ShieldAlert className="h-4 w-4" />
            ) : (
              <Lock className="h-4 w-4" />
            )}
            <span>Restricted Operations</span>
          </div>
          <h1 className="mt-3 text-xl font-medium text-[#111111]">
            Operations Access Required
          </h1>
          <p className="mt-2 text-sm text-[#252522]">
            {actor
              ? "Your account does not carry ADMIN, CURATOR, or ATELIER_STAFF permissions."
              : "Please sign in with an authorised operations account to view RECON recovery status."}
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

  const summary = data?.outbox_summary ?? {};

  return (
    <div className="auren-container auren-page-py">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-[#EAE8E2] pb-8">
        <div>
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            AUREN × RECON Operations · {actor.role}
          </p>
          <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
            Outbox & Recovery Operations
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-[#252522]">
            Transactional outbox delivery to Kafka and RECON-authorised internal
            recovery outcomes. PII-free operational telemetry only.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadStatus()}
          className="inline-flex items-center gap-2 border border-[#252522]/30 px-4 py-2 text-xs uppercase tracking-[0.14em] text-[#111111] hover:border-[#111111]"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {error ? (
        <div className="mt-6 border border-[#792F36]/30 bg-[#792F36]/10 p-4 text-xs text-[#792F36]">
          {error}
        </div>
      ) : null}

      <div className="mt-8 grid gap-4 sm:grid-cols-4">
        {(["PUBLISHED", "PENDING", "CLAIMED", "FAILED"] as const).map((k) => (
          <div key={k} className="border border-[#EAE8E2] bg-[#F7F6F3] p-5">
            <p className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
              Outbox {k}
            </p>
            <p className="mt-2 text-2xl font-medium text-[#111111]">
              {summary[k] ?? 0}
            </p>
          </div>
        ))}
      </div>

      <section className="mt-10">
        <h2 className="text-base font-medium text-[#111111]">
          RECON-Authorised Recovery Executions
        </h2>
        <p className="mt-1 text-xs text-[#888780]">
          Idempotent recovery actions executed on AUREN and their resulting order states.
        </p>
        {!data || data.recovery_records.length === 0 ? (
          <div className="mt-4 border border-[#EAE8E2] p-6 text-xs text-[#888780]">
            No internal recovery operations recorded.
          </div>
        ) : (
          <div className="mt-4 overflow-x-auto border border-[#EAE8E2]">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#EAE8E2] bg-[#EAE8E2]/50 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
                <tr>
                  <th className="px-4 py-3 font-medium">Reference</th>
                  <th className="px-4 py-3 font-medium">Operation</th>
                  <th className="px-4 py-3 font-medium">Execution</th>
                  <th className="px-4 py-3 font-medium">Order State</th>
                  <th className="px-4 py-3 font-medium">Requested By</th>
                  <th className="px-4 py-3 font-medium">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAE8E2]">
                {data.recovery_records.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-mono text-[11px] text-[#111111]">
                      {r.merchant_reference}
                    </td>
                    <td className="px-4 py-3 text-[#252522]">{r.operation_type}</td>
                    <td className="px-4 py-3 font-medium text-[#111111]">{r.status}</td>
                    <td className="px-4 py-3 text-[#252522]">
                      {r.order_status ? `${r.order_status} (${r.payment_status ?? "—"})` : "—"}
                    </td>
                    <td className="px-4 py-3 text-[#888780]">{r.requested_by_service}</td>
                    <td className="px-4 py-3 text-[#888780]">
                      {r.created_at ? formatShortDate(r.created_at) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="mt-10">
        <h2 className="text-base font-medium text-[#111111]">
          Recent Outbox Events
        </h2>
        <p className="mt-1 text-xs text-[#888780]">
          Latest PII-free domain events queued for Apache Kafka delivery.
        </p>
        {!data || data.recent_outbox_events.length === 0 ? (
          <div className="mt-4 border border-[#EAE8E2] p-6 text-xs text-[#888780]">
            No outbox events recorded yet.
          </div>
        ) : (
          <div className="mt-4 overflow-x-auto border border-[#EAE8E2]">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#EAE8E2] bg-[#EAE8E2]/50 text-[10px] uppercase tracking-[0.14em] text-[#252522]">
                <tr>
                  <th className="px-4 py-3 font-medium">Event Type</th>
                  <th className="px-4 py-3 font-medium">Reference</th>
                  <th className="px-4 py-3 font-medium">Topic</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium text-right">Retries</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAE8E2]">
                {data.recent_outbox_events.map((e) => (
                  <tr key={e.id}>
                    <td className="px-4 py-3 font-medium text-[#111111]">
                      {e.event_type}
                    </td>
                    <td className="px-4 py-3 font-mono text-[11px] text-[#252522]">
                      {e.merchant_reference}
                    </td>
                    <td className="px-4 py-3 font-mono text-[11px] text-[#888780]">
                      {e.topic}
                    </td>
                    <td className="px-4 py-3 text-[#252522]">{e.status}</td>
                    <td className="px-4 py-3 text-right text-[#888780]">
                      {e.retry_count}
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
