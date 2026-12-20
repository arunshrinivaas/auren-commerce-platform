"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Lock } from "lucide-react";

import { ApiClientError, commerceApi } from "@/lib/api-client";
import type { BespokeCommission, Customer, ProductDetail } from "@/types/commerce";

interface BespokeCommissionRequestFormProps {
  product: ProductDetail;
}

export function BespokeCommissionRequestForm({
  product,
}: BespokeCommissionRequestFormProps) {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [authChecked, setAuthChecked] = useState(false);

  const [consultationMode, setConsultationMode] = useState<
    "Private Atelier" | "Virtual Video"
  >("Private Atelier");
  const [preferredTiming, setPreferredTiming] = useState("Weekday Afternoon");
  const [requirements, setRequirements] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdCommission, setCreatedCommission] =
    useState<BespokeCommission | null>(null);

  useEffect(() => {
    let active = true;
    commerceApi
      .getMe()
      .then((me) => {
        if (active) setCustomer(me);
      })
      .catch(() => {
        if (active) setCustomer(null);
      })
      .finally(() => {
        if (active) setAuthChecked(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);

    const compiledNotes = [
      `Consultation Format: ${consultationMode}`,
      `Preferred Timing: ${preferredTiming}`,
      requirements.trim() ? `Client Requirements: ${requirements.trim()}` : "",
    ]
      .filter(Boolean)
      .join(" | ");

    try {
      const commission = await commerceApi.createBespokeCommission({
        product_slug: product.slug,
        consultation_notes: compiledNotes,
      });
      setCreatedCommission(commission);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to submit bespoke commission request."
        );
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (!authChecked) {
    return (
      <p className="text-xs uppercase tracking-[0.16em] text-[#888780]">
        Checking membership session...
      </p>
    );
  }

  if (!customer) {
    return (
      <div className="border border-[#252522]/20 bg-[#EAE8E2]/40 p-6 space-y-4">
        <div className="flex items-start gap-3">
          <Lock className="mt-0.5 h-4 w-4 shrink-0 text-[#252522]" />
          <div className="space-y-1">
            <p className="text-sm font-medium text-[#111111]">
              Sign in required to request an Atelier Bespoke commission
            </p>
            <p className="text-xs leading-relaxed text-[#888780]">
              Atelier Bespoke consultations require an authenticated customer account with
              eligible Privé or Atelier membership entitlements.
            </p>
          </div>
        </div>
        <Link
          href={`/account?next=/form/${product.slug}`}
          className="inline-block border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.18em] text-[#F5F3EE]"
        >
          Sign In / Account
        </Link>
      </div>
    );
  }

  if (createdCommission) {
    return (
      <div className="border border-[#111111] bg-[#EAE8E2]/45 p-6 space-y-4">
        <div className="flex items-start gap-3">
          <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#111111]" />
          <div className="space-y-1">
            <p className="text-xs uppercase tracking-[0.16em] text-[#888780]">
              Commission Registered
            </p>
            <h2 className="text-lg font-medium text-[#111111]">
              {createdCommission.commission_number}
            </h2>
            <p className="text-xs text-[#252522]">
              Status: {createdCommission.status}. Your atelier consultation request has been
              logged. Checkout remains gated until pattern revisions are reviewed and
              explicitly approved by you.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-3 pt-2">
          <Link
            href={`/account/commissions/${createdCommission.id}`}
            className="border border-[#111111] bg-[#111111] px-5 py-2.5 text-xs uppercase tracking-[0.16em] text-[#F5F3EE]"
          >
            Open Commission Workspace
          </Link>
          <Link
            href="/account/commissions"
            className="border border-[#252522]/35 px-5 py-2.5 text-xs uppercase tracking-[0.16em] text-[#111111]"
          >
            All Commissions
          </Link>
        </div>
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-5 border border-[#252522]/20 bg-[#F7F6F3] p-6"
    >
      <div>
        <h2 className="text-sm font-semibold uppercase tracking-[0.16em] text-[#111111]">
          Request Bespoke Consultation
        </h2>
        <p className="mt-1 text-xs text-[#888780]">
          No payment is taken at request. Pattern development and explicit client approval
          occur prior to final checkout.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label
            htmlFor="bespoke-consultation-mode"
            className="block text-xs text-[#252522]"
          >
            Consultation Preference
          </label>
          <select
            id="bespoke-consultation-mode"
            value={consultationMode}
            onChange={(e) =>
              setConsultationMode(
                e.target.value as "Private Atelier" | "Virtual Video"
              )
            }
            className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
          >
            <option value="Private Atelier">Private Atelier Appointment</option>
            <option value="Virtual Video">Virtual Video Consultation</option>
          </select>
        </div>

        <div>
          <label htmlFor="bespoke-timing" className="block text-xs text-[#252522]">
            Preferred Window
          </label>
          <select
            id="bespoke-timing"
            value={preferredTiming}
            onChange={(e) => setPreferredTiming(e.target.value)}
            className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-xs text-[#111111]"
          >
            <option value="Weekday Morning">Weekday Morning</option>
            <option value="Weekday Afternoon">Weekday Afternoon</option>
            <option value="Saturday Appointment">Saturday Appointment</option>
          </select>
        </div>
      </div>

      <div>
        <label htmlFor="bespoke-requirements" className="block text-xs text-[#252522]">
          Garment Requirements &amp; Fit Preferences
        </label>
        <textarea
          id="bespoke-requirements"
          rows={4}
          required
          value={requirements}
          onChange={(e) => setRequirements(e.target.value)}
          placeholder="Describe silhouette preferences, posture notes, cloth weight, or finishing intentions..."
          className="mt-1 w-full border border-[#252522]/25 bg-transparent px-3 py-2 text-sm text-[#111111] focus:border-[#111111] focus:outline-none"
        />
      </div>

      {error && (
        <div className="flex items-start gap-2 border border-[#792F36]/40 bg-[#792F36]/10 p-3 text-xs text-[#792F36]">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="w-full border border-[#111111] bg-[#111111] px-6 py-3.5 text-xs uppercase tracking-[0.18em] text-[#F5F3EE] hover:bg-[#252522] disabled:opacity-40"
      >
        {submitting ? "Submitting Request..." : "Submit Commission Request"}
      </button>
    </form>
  );
}
