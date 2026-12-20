import { notFound, redirect } from "next/navigation";
import React, { Suspense } from "react";

import { GroupedProductCatalog } from "@/components/product/GroupedProductCatalog";
import { ProductFilters } from "@/components/product/ProductFilters";
import { fetchCategories, fetchProducts } from "@/lib/server-api";

export const dynamic = "force-dynamic";

const DEPARTMENT_SLUGS = new Set([
  "clothing",
  "footwear",
  "accessories",
  "form",
  "rituals",
]);

interface CategoryPageProps {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{
    ready_to_ship?: string;
    size?: string;
    color?: string;
    sort?: "newest" | "price_asc" | "price_desc";
  }>;
}

export default async function CategoryPage({
  params,
  searchParams,
}: CategoryPageProps) {
  const { slug } = await params;
  const query = await searchParams;

  if (DEPARTMENT_SLUGS.has(slug)) {
    const next = new URLSearchParams({ department: slug });
    if (query.ready_to_ship) next.set("ready_to_ship", query.ready_to_ship);
    if (query.size) next.set("size", query.size);
    if (query.color) next.set("color", query.color);
    if (query.sort) next.set("sort", query.sort);
    redirect(`/shop?${next.toString()}`);
  }

  const categories = await fetchCategories().catch(() => []);
  const currentCategory = categories.find((c) => c.slug === slug);
  if (categories.length > 0 && !currentCategory) {
    notFound();
  }

  const productsData = await fetchProducts({
    category: slug,
    ready_to_ship: query.ready_to_ship === "true" ? true : undefined,
    size: query.size,
    color: query.color,
    sort: query.sort || "newest",
    page_size: 24,
  }).catch(() => ({
    items: [],
    total: 0,
    page: 1,
    page_size: 24,
    total_pages: 1,
  }));

  return (
    <div className="auren-container auren-page-py">
      <div className="mb-8 max-w-xl">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          Category
        </p>
        <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
          {currentCategory?.name || slug}
        </h1>
        {currentCategory?.description ? (
          <p className="mt-3 text-sm leading-relaxed text-[#252522]">
            {currentCategory.description}
          </p>
        ) : null}
      </div>

      <Suspense fallback={null}>
        <ProductFilters
          categories={categories}
          total={productsData.total}
          hideCategoryFilter
        />
      </Suspense>

      {productsData.items.length === 0 ? (
        <div className="py-20 text-center text-sm text-[#888780]">
          No garments match your current filter selection.
        </div>
      ) : (
        <GroupedProductCatalog products={productsData.items} />
      )}
    </div>
  );
}
