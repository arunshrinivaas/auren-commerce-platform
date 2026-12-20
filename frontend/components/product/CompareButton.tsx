"use client";

import { ArrowLeftRight } from "lucide-react";
import React, { useState } from "react";

import { useDiscovery } from "@/hooks/useDiscovery";

interface CompareButtonProps {
  productId: string;
  productSlug: string;
  productName: string;
  variant?: "icon" | "button";
  className?: string;
}

export function CompareButton({
  productId,
  productSlug,
  productName,
  variant = "icon",
  className = "",
}: CompareButtonProps) {
  const { isCompared, toggleCompare } = useDiscovery();
  const [busy, setBusy] = useState(false);
  const [limitMsg, setLimitMsg] = useState<string | null>(null);
  const compared = isCompared(productId);

  async function handleClick(e: React.MouseEvent) {
    e.preventDefault();
    e.stopPropagation();
    if (busy) return;
    setBusy(true);
    setLimitMsg(null);
    try {
      await toggleCompare(productId);
    } catch (err) {
      setLimitMsg(
        err instanceof Error ? err.message : "Maximum 4 items can be compared."
      );
    } finally {
      setBusy(false);
    }
  }

  if (variant === "button") {
    return (
      <div className="space-y-1.5">
        <button
          type="button"
          onClick={handleClick}
          disabled={busy}
          aria-pressed={compared}
          data-testid={`compare-toggle-${productSlug}`}
          className={`flex w-full items-center justify-center gap-2 border py-3 text-xs font-medium uppercase tracking-[0.16em] transition-colors ${
            compared
              ? "border-[#111111] bg-[#EAE8E2]/60 text-[#111111]"
              : "border-[#252522]/30 bg-transparent text-[#252522] hover:border-[#111111] hover:text-[#111111]"
          } ${className}`}
        >
          <ArrowLeftRight className="h-3.5 w-3.5 stroke-[1.6]" />
          <span>{compared ? "In Comparison" : "Add to Compare"}</span>
        </button>
        {limitMsg ? (
          <p role="alert" className="text-[11px] text-[#792F36]">
            {limitMsg}
          </p>
        ) : null}
      </div>
    );
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={busy}
      aria-pressed={compared}
      title={
        limitMsg ||
        (compared
          ? `Remove ${productName} from comparison`
          : `Compare ${productName}`)
      }
      aria-label={
        compared
          ? `Remove ${productName} from comparison`
          : `Add ${productName} to comparison`
      }
      data-testid={`compare-card-toggle-${productSlug}`}
      className={`flex h-8 w-8 items-center justify-center border transition-colors ${
        compared
          ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
          : "border-[#252522]/15 bg-[#F7F6F3]/92 text-[#252522] hover:border-[#111111] hover:text-[#111111]"
      } ${className}`}
    >
      <ArrowLeftRight className="h-3.5 w-3.5 stroke-[1.6]" />
    </button>
  );
}
