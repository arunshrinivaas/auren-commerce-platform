import React, { Suspense } from "react";

import { GroupedProductCatalog } from "@/components/product/GroupedProductCatalog";
import { ProductFilters } from "@/components/product/ProductFilters";
import { fetchCategories, fetchProducts } from "@/lib/server-api";

export const dynamic = "force-dynamic";

interface NewArrivalsPageProps {
  searchParams: Promise<{
    category?: string;
    size?: string;
    color?: string;
    sort?: "newest" | "price_asc" | "price_desc";
  }>;
}

export default async function NewArrivalsPage({
  searchParams,
}: NewArrivalsPageProps) {
  const params = await searchParams;
  const [categories, productsData] = await Promise.all([
    fetchCategories().catch(() => []),
    fetchProducts({
      new_arrival: true,
      category: params.category,
      size: params.size,
      color: params.color,
      sort: params.sort || "newest",
      page_size: 24,
    }).catch(() => ({
      items: [],
      total: 0,
      page: 1,
      page_size: 24,
      total_pages: 1,
    })),
  ]);

  return (
    <div className="auren-container auren-page-py">
      <div className="mb-8 max-w-xl">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          Current Season
        </p>
        <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
          New Arrivals
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-[#252522]">
          Latest additions across unlined outerwear, fine merino knitwear, and
          pleated wool tailoring.
        </p>
      </div>

      <Suspense fallback={null}>
        <ProductFilters categories={categories} total={productsData.total} />
      </Suspense>

      {productsData.items.length === 0 ? (
        <div className="py-20 text-center text-sm text-[#888780]">
          No new arrivals match your current selection.
        </div>
      ) : (
        <GroupedProductCatalog products={productsData.items} />
      )}
    </div>
  );
}
