"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import React from "react";

import type { Category } from "@/types/commerce";

interface ProductFiltersProps {
  categories: Category[];
  total: number;
  hideCategoryFilter?: boolean;
}

const SIZES = ["XS", "S", "M", "L", "XL", "28", "30", "32", "34", "36", "OS"];
const COLORS = ["Warm White", "Stone", "Charcoal", "Black", "Oxblood", "Muted Grey"];

export function ProductFilters({
  categories,
  total,
  hideCategoryFilter = false,
}: ProductFiltersProps) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const activeDepartment = searchParams.get("department") || "";
  const activeCategory = searchParams.get("category") || "";
  const activeSize = searchParams.get("size") || "";
  const activeColor = searchParams.get("color") || "";
  const activeReadyToShip = searchParams.get("ready_to_ship") === "true";
  const activeSort = searchParams.get("sort") || "newest";
  const activeQuery = searchParams.get("q") || "";

  function updateFilter(key: string, value: string) {
    const next = new URLSearchParams(searchParams.toString());
    if (value) {
      next.set(key, value);
    } else {
      next.delete(key);
    }
    next.delete("page");
    const qs = next.toString();
    router.push(qs ? `${pathname}?${qs}` : pathname);
  }

  function resetAll() {
    if (activeDepartment) {
      router.push(`${pathname}?department=${encodeURIComponent(activeDepartment)}`);
    } else {
      router.push(pathname);
    }
  }

  const hasFilters = Boolean(
    activeCategory ||
      activeSize ||
      activeColor ||
      activeReadyToShip ||
      activeQuery ||
      activeSort !== "newest"
  );

  return (
    <div className="@container border-y border-[#EAE8E2] py-4">
      <div className="flex flex-col gap-4 @min-[860px]:flex-row @min-[860px]:items-center @min-[860px]:justify-between">
        <div className="flex flex-wrap items-center gap-2.5 @min-[600px]:gap-3">
          <button
            type="button"
            data-testid="ready-to-ship-filter"
            aria-pressed={activeReadyToShip}
            onClick={() => updateFilter("ready_to_ship", activeReadyToShip ? "" : "true")}
            className={`border px-3 py-2 text-xs uppercase tracking-[0.12em] transition-colors ${
              activeReadyToShip
                ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                : "border-[#252522]/20 bg-[#F7F6F3] text-[#252522] hover:border-[#111111]"
            }`}
          >
            Ready to Ship
          </button>

          {!hideCategoryFilter ? (
            <select
              aria-label="Filter by category"
              value={activeCategory}
              onChange={(e) => updateFilter("category", e.target.value)}
              className="border border-[#252522]/20 bg-[#F7F6F3] px-3 py-2 text-xs uppercase tracking-[0.12em] text-[#252522] focus:border-[#111111] focus:outline-none"
            >
              <option value="">All Categories</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.slug}>
                  {cat.name}
                </option>
              ))}
            </select>
          ) : null}

          <select
            aria-label="Filter by size"
            value={activeSize}
            onChange={(e) => updateFilter("size", e.target.value)}
            className="border border-[#252522]/20 bg-[#F7F6F3] px-3 py-2 text-xs uppercase tracking-[0.12em] text-[#252522] focus:border-[#111111] focus:outline-none"
          >
            <option value="">All Sizes</option>
            {SIZES.map((s) => (
              <option key={s} value={s}>
                Size {s}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by colour"
            value={activeColor}
            onChange={(e) => updateFilter("color", e.target.value)}
            className="border border-[#252522]/20 bg-[#F7F6F3] px-3 py-2 text-xs uppercase tracking-[0.12em] text-[#252522] focus:border-[#111111] focus:outline-none"
          >
            <option value="">All Colours</option>
            {COLORS.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          {hasFilters ? (
            <button
              type="button"
              onClick={resetAll}
              className="text-xs uppercase tracking-[0.12em] text-[#792F36] underline ml-1"
            >
              Clear
            </button>
          ) : null}
        </div>

        <div className="flex items-center justify-between gap-4 lg:justify-end">
          <span className="text-xs uppercase tracking-[0.12em] text-[#888780]">
            {total} {total === 1 ? "Product" : "Products"}
          </span>

          <select
            aria-label="Sort products"
            value={activeSort}
            onChange={(e) => updateFilter("sort", e.target.value)}
            className="border border-[#252522]/20 bg-[#F7F6F3] px-3 py-2 text-xs uppercase tracking-[0.12em] text-[#252522] focus:border-[#111111] focus:outline-none"
          >
            <option value="newest">Sort: Newest</option>
            <option value="price_asc">Price: Low to High</option>
            <option value="price_desc">Price: High to Low</option>
          </select>
        </div>
      </div>

      {activeQuery ? (
        <p className="mt-3 text-xs text-[#888780]">
          Showing results for <span className="text-[#111111]">&ldquo;{activeQuery}&rdquo;</span>
        </p>
      ) : null}
    </div>
  );
}
