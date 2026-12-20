"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";
import { ArrowRight, Lock } from "lucide-react";

import { commerceApi } from "@/lib/api-client";
import { formatShortDate } from "@/lib/format";
import type { BespokeCommission, Customer } from "@/types/commerce";

export function BespokeCommissionDashboard() {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [commissions, setCommissions] = useState<BespokeCommission[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    commerceApi
      .getMe()
      .then(async (me) => {
        if (!active) return;
        setCustomer(me);
        const list = await commerceApi.listBespokeCommissions();
        if (active) setCommissions(list);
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
  }, []);

  if (loading) {
    return (
      <div className="auren-container auren-page-py">
        <p className="text-xs uppercase tracking-[0.16em] text-[#888780]">
          Loading bespoke commissions...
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
            Sign in to view your Atelier Bespoke commissions, pattern revisions, approvals,
            and manufacturing progress.
          </p>
          <Link
            href="/account?next=/account/commissions"
            className="inline-block border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.18em] text-[#F5F3EE]"
          >
            Go to Account Sign In
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="auren-container auren-page-py space-y-8">
      <div className="border-b border-[#EAE8E2] pb-6">
        <nav
          aria-label="Breadcrumb"
          className="mb-4 text-[11px] uppercase tracking-[0.16em] text-[#888780]"
        >
          <Link href="/account" className="hover:text-[#111111]">
            Account
          </Link>
          <span className="mx-2">/</span>
          <span className="text-[#111111]">Bespoke Commissions</span>
        </nav>

        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="auren-h1 font-medium text-[#111111]">
              Atelier Bespoke Commissions
            </h1>
            <p className="mt-1.5 text-xs text-[#888780]">
              Review consultations, pattern revisions, approvals, and production status.
            </p>
          </div>
          <Link
            href="/bespoke"
            className="border border-[#252522]/30 px-4 py-2 text-[11px] uppercase tracking-[0.16em] text-[#111111] hover:border-[#111111]"
          >
            Atelier Bespoke Overview
          </Link>
        </div>
      </div>

      {commissions.length === 0 ? (
        <div className="border border-[#EAE8E2] bg-[#EAE8E2]/25 p-10 text-center space-y-4">
          <p className="text-sm font-medium text-[#111111]">
            You have no Atelier Bespoke commissions yet.
          </p>
          <p className="mx-auto max-w-md text-xs leading-relaxed text-[#888780]">
            Explore eligible Atelier Bespoke services to request a private consultation
            and begin an individually patterned garment.
          </p>
          <Link
            href="/bespoke"
            className="inline-block border border-[#111111] bg-[#111111] px-6 py-3 text-xs uppercase tracking-[0.16em] text-[#F5F3EE]"
          >
            Explore Atelier Bespoke
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {commissions.map((comm) => (
            <Link
              key={comm.id}
              href={`/account/commissions/${comm.id}`}
              className="flex flex-col justify-between gap-4 border border-[#252522]/20 p-6 transition-colors hover:border-[#111111] sm:flex-row sm:items-center"
            >
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2.5">
                  <span className="text-base font-medium text-[#111111]">
                    {comm.commission_number}
                  </span>
                  <span className="border border-[#252522]/25 px-2 py-0.5 text-[10px] uppercase tracking-[0.16em] text-[#252522]">
                    {comm.status.replace(/_/g, " ")}
                  </span>
                </div>
                <p className="text-xs text-[#252522]">
                  {comm.product_name || "Atelier Bespoke Service"}
                </p>
                <p className="text-[11px] text-[#888780]">
                  Requested {formatShortDate(comm.created_at)}
                  {comm.consultation_scheduled_at
                    ? ` · Consultation ${formatShortDate(comm.consultation_scheduled_at)}`
                    : ""}
                </p>
              </div>
              <span className="inline-flex items-center gap-1.5 text-xs uppercase tracking-[0.16em] text-[#111111]">
                <span>Open Workspace</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
