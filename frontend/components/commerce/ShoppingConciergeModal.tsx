"use client";

import { ArrowRight, X } from "lucide-react";
import Link from "next/link";
import React, { useState } from "react";

import { getShoppingAssistantStatus } from "@/lib/assistant";

interface ShoppingConciergeModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function ShoppingConciergeModal({
  isOpen,
  onClose,
}: ShoppingConciergeModalProps) {
  const [query, setQuery] = useState("");
  const [submittedPrompt, setSubmittedPrompt] = useState<string | null>(null);
  const status = getShoppingAssistantStatus();

  if (!isOpen) return null;

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setSubmittedPrompt(query.trim());
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-[#111111]/40 p-4 sm:items-center"
      role="dialog"
      aria-modal="true"
      aria-label="AUREN Sizing and Discovery Service"
    >
      <div className="w-full max-w-lg border border-[#EAE8E2] bg-[#F7F6F3] p-6 sm:p-8">
        <div className="flex items-start justify-between border-b border-[#EAE8E2] pb-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              Client Service
            </p>
            <h2 className="mt-1 text-lg font-medium text-[#111111]">
              Sizing &amp; Garment Discovery
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close service dialog"
            className="p-1 text-[#252522] hover:text-[#111111]"
          >
            <X className="h-5 w-5 stroke-[1.5]" />
          </button>
        </div>

        <p className="mt-4 text-xs leading-relaxed text-[#252522]">
          Describe what you are looking for—occasion, silhouette, fabric weight,
          or sizing question—to prepare a discovery query.
        </p>

        <form onSubmit={handleSubmit} className="mt-4 flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g., Breathable overshirt for layering in charcoal"
            className="flex-1 border border-[#252522]/25 bg-transparent px-3 py-2.5 text-sm text-[#111111] placeholder:text-[#888780] focus:border-[#111111] focus:outline-none"
          />
          <button
            type="submit"
            className="flex items-center gap-1.5 border border-[#111111] bg-[#111111] px-4 py-2.5 text-xs font-medium uppercase tracking-[0.14em] text-[#F7F6F3] hover:bg-[#252522]"
          >
            <span>Ask</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </form>

        {submittedPrompt ? (
          <div className="mt-4 border border-[#EAE8E2] bg-[#EAE8E2]/50 p-4 text-xs text-[#252522]">
            <p className="font-medium text-[#111111]">
              Query noted: &ldquo;{submittedPrompt}&rdquo;
            </p>
            <p className="mt-1.5 text-[#888780]">{status.reason}</p>
            <div className="mt-3 flex flex-wrap gap-3">
              <Link
                href={`/shop?q=${encodeURIComponent(submittedPrompt)}`}
                onClick={onClose}
                className="underline text-[#111111]"
              >
                Search catalogue for this query
              </Link>
              <Link
                href="/contact"
                onClick={onClose}
                className="underline text-[#792F36]"
              >
                Contact an atelier advisor
              </Link>
            </div>
          </div>
        ) : (
          <p className="mt-4 text-[11px] text-[#888780]">{status.reason}</p>
        )}
      </div>
    </div>
  );
}
