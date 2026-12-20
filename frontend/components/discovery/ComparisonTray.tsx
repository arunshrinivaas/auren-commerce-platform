"use client";

import { ArrowLeftRight, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import React from "react";

import { useDiscovery } from "@/hooks/useDiscovery";

export function ComparisonTray() {
  const pathname = usePathname();
  const { comparison, removeCompare, clearCompare } = useDiscovery();

  if (!comparison || comparison.count === 0 || pathname === "/compare") {
    return null;
  }

  return (
    <div
      data-testid="comparison-tray"
      className="fixed bottom-4 left-1/2 z-40 w-[calc(100%-2rem)] max-w-2xl -translate-x-1/2 border border-[#111111] bg-[#F7F6F3] px-4 py-3 shadow-lg"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <ArrowLeftRight className="h-4 w-4 shrink-0 text-[#111111]" />
          <p className="text-xs font-medium uppercase tracking-[0.14em] text-[#111111]">
            Compare{" "}
            <span data-testid="comparison-tray-count">
              ({comparison.count}/{comparison.max_items})
            </span>
          </p>
          <div className="hidden sm:flex items-center gap-1.5 overflow-hidden">
            {comparison.items.map((item) => (
              <span
                key={item.product_id}
                className="inline-flex items-center gap-1 border border-[#EAE8E2] bg-[#EAE8E2]/45 px-2 py-0.5 text-[11px] text-[#252522]"
              >
                <span className="max-w-[110px] truncate">{item.name}</span>
                <button
                  type="button"
                  onClick={() => void removeCompare(item.product_id)}
                  aria-label={`Remove ${item.name} from comparison`}
                  className="text-[#888780] hover:text-[#111111]"
                >
                  <X className="h-3 w-3" />
                </button>
              </span>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void clearCompare()}
            className="px-2.5 py-1.5 text-[11px] uppercase tracking-[0.12em] text-[#888780] hover:text-[#111111]"
          >
            Clear
          </button>
          <Link
            href="/compare"
            data-testid="comparison-tray-open"
            className="border border-[#111111] bg-[#111111] px-4 py-1.5 text-[11px] font-medium uppercase tracking-[0.14em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
          >
            Compare Now
          </Link>
        </div>
      </div>
    </div>
  );
}
