import { ArrowRight } from "lucide-react";
import Link from "next/link";
import React, { Suspense } from "react";

import { StylistRecommendationSection } from "@/components/intelligence/native/StylistRecommendationSection";
import { GroupedProductCatalog } from "@/components/product/GroupedProductCatalog";
import { ProductFilters } from "@/components/product/ProductFilters";
import { MediaFrame } from "@/components/shared/MediaFrame";
import { fetchCategories, fetchProducts } from "@/lib/server-api";
import type { Category, PaginatedProducts } from "@/types/commerce";

export const dynamic = "force-dynamic";

interface ShopPageProps {
  searchParams: Promise<{
    department?: string;
    category?: string;
    collection?: string;
    ready_to_ship?: string;
    size?: string;
    color?: string;
    q?: string;
    sort?: "newest" | "price_asc" | "price_desc";
    page?: string;
  }>;
}

interface DepartmentMeta {
  slug: string;
  name: string;
  title: string;
  description: string;
  imagePath: string;
}

const DEPARTMENTS: DepartmentMeta[] = [
  {
    slug: "clothing",
    name: "Clothing",
    title: "AUREN Clothing",
    description:
      "Architectural shirting, tailored wool trousers, raw selvedge denim, outerwear, and fine-gauge knitwear.",
    imagePath: "/images/editorial/architectural-essentials.jpg",
  },
  {
    slug: "footwear",
    name: "Footwear",
    title: "AUREN Footwear",
    description:
      "Minimalist leather sneakers, Goodyear-welted loafers, dress derbies, and seasonal boots.",
    imagePath: "/images/editorial/everyday-structure.jpg",
  },
  {
    slug: "accessories",
    name: "Accessories",
    title: "AUREN Accessories",
    description:
      "Sterling jewellery, structured leather carry, acetate eyewear, small leather objects, and daily essentials.",
    imagePath: "/images/products/minimal-leather-belt/front.jpg",
  },
  {
    slug: "form",
    name: "Form",
    title: "AUREN Form",
    description:
      "Everyday anatomical underwear alongside made-to-order Customised Essentials and Atelier Bespoke tailoring.",
    imagePath: "/images/concepts/classic-woven-boxer/front.jpg",
  },
  {
    slug: "rituals",
    name: "Rituals",
    title: "AUREN Rituals",
    description:
      "Private-label skincare, hair styling, precision grooming tools, fine fragrance, and body care.",
    imagePath: "/images/concepts/daily-facial-cleanser/front.jpg",
  },
];

const SUBCATEGORY_LABEL_OVERRIDES: Record<string, string> = {
  underwear: "Underwear & Essentials",
};

export default async function ShopPage({ searchParams }: ShopPageProps) {
  const params = await searchParams;
  const activeDepartment = params.department || "";
  const activeCategory = params.category || "";
  const page = Math.max(1, Number(params.page) || 1);

  const hasQueryOrFilters = Boolean(
    activeDepartment ||
      activeCategory ||
      params.collection ||
      params.ready_to_ship ||
      params.size ||
      params.color ||
      params.q ||
      params.sort ||
      params.page
  );

  // Level 1: Main Shop Department Directory (/shop with no filters)
  if (!hasQueryOrFilters) {
    let allCategories: Category[] = [];
    let directoryError: string | null = null;
    try {
      allCategories = await fetchCategories();
    } catch (err) {
      directoryError =
        err instanceof Error ? err.message : "Unable to load AUREN catalogue.";
    }
    const countsByDept = new Map<string, number>();
    for (const cat of allCategories) {
      if (!cat.department_slug) continue;
      countsByDept.set(
        cat.department_slug,
        (countsByDept.get(cat.department_slug) ?? 0) + cat.product_count
      );
    }

    return (
      <div className="auren-container auren-page-py">
        {directoryError ? (
          <div className="mb-6 border border-[#792F36]/30 bg-[#792F36]/10 p-4 text-xs text-[#792F36]">
            {directoryError}
          </div>
        ) : null}
        <div className="flex flex-col gap-4 border-b border-[#EAE8E2] pb-6 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              AUREN Catalogue
            </p>
            <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
              Shop by Department
            </h1>
            <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[#252522]">
              Explore AUREN across five dedicated houses. Select a department to browse its curated subcategories and silhouettes.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Link
              href="/shop?ready_to_ship=true"
              data-testid="shop-ready-to-ship-link"
              className="inline-flex shrink-0 items-center gap-2 border border-[#111111] bg-[#111111] px-4 py-2.5 text-[11px] font-medium uppercase tracking-[0.16em] text-[#F7F6F3] transition-colors hover:bg-[#792F36]"
            >
              <span>Ready to Ship</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
            <Link
              href="/shop?sort=newest"
              data-testid="view-all-catalogue-link"
              className="inline-flex shrink-0 items-center gap-2 border border-[#111111] px-4 py-2.5 text-[11px] font-medium uppercase tracking-[0.16em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-[#F7F6F3]"
            >
              <span>View All 100 Pieces</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

        <div
          data-testid="shop-departments-grid"
          className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-5"
        >
          {DEPARTMENTS.map((dept) => {
            const count = countsByDept.get(dept.slug) ?? 0;
            return (
              <Link
                key={dept.slug}
                href={`/shop?department=${dept.slug}`}
                data-testid={`department-card-${dept.slug}`}
                className="group flex flex-col border border-[#EAE8E2] bg-[#F7F6F3] transition-colors hover:border-[#111111]"
              >
                <div className="overflow-hidden">
                  <MediaFrame
                    imagePath={dept.imagePath}
                    alt={dept.title}
                    label={dept.name}
                    sublabel={`${count} Products`}
                    aspectClass="aspect-[4/5] w-full"
                  />
                </div>
                <div className="flex flex-1 flex-col justify-between p-4">
                  <div>
                    <div className="flex items-baseline justify-between gap-2">
                      <h2 className="text-base font-medium text-[#111111] group-hover:text-[#792F36]">
                        {dept.name}
                      </h2>
                      <span className="shrink-0 text-[11px] uppercase tracking-[0.12em] text-[#888780]">
                        {count} {count === 1 ? "item" : "items"}
                      </span>
                    </div>
                    <p className="mt-2 text-xs leading-relaxed text-[#252522] line-clamp-3">
                      {dept.description}
                    </p>
                  </div>
                  <div className="mt-4 flex items-center gap-1.5 border-t border-[#EAE8E2] pt-3 text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111]">
                    <span>Explore {dept.name}</span>
                    <ArrowRight className="h-3 w-3 transition-transform group-hover:translate-x-0.5" />
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    );
  }

  // Level 2: Department Landing & Filtered Catalogue
  const activeDeptMeta = DEPARTMENTS.find((d) => d.slug === activeDepartment) || null;
  let categories: Category[] = [];
  let productsData: PaginatedProducts = {
    items: [],
    total: 0,
    page: 1,
    page_size: 24,
    total_pages: 1,
  };
  let errorMsg: string | null = null;

  try {
    const [cats, prods] = await Promise.all([
      fetchCategories(activeDepartment || undefined),
      fetchProducts({
        department: activeDepartment || undefined,
        category: activeCategory || undefined,
        collection: params.collection,
        ready_to_ship: params.ready_to_ship === "true" ? true : undefined,
        size: params.size,
        color: params.color,
        q: params.q,
        sort: params.sort || "newest",
        page,
        page_size: 24,
      }),
    ]);
    categories = cats.filter((c) => c.product_count > 0);
    productsData = prods;
  } catch (err) {
    errorMsg =
      err instanceof Error ? err.message : "Unable to load AUREN catalogue.";
  }

  const departmentTotal = activeDepartment
    ? categories.reduce((sum, c) => sum + c.product_count, 0)
    : productsData.total;

  const activeCategoryObj =
    categories.find((c) => c.slug === activeCategory) || null;
  const activeCategoryDisplay = activeCategoryObj
    ? SUBCATEGORY_LABEL_OVERRIDES[activeCategoryObj.slug] || activeCategoryObj.name
    : "";

  function pageHref(targetPage: number) {
    const next = new URLSearchParams();
    if (activeDepartment) next.set("department", activeDepartment);
    if (activeCategory) next.set("category", activeCategory);
    if (params.collection) next.set("collection", params.collection);
    if (params.ready_to_ship) next.set("ready_to_ship", params.ready_to_ship);
    if (params.size) next.set("size", params.size);
    if (params.color) next.set("color", params.color);
    if (params.q) next.set("q", params.q);
    if (params.sort) next.set("sort", params.sort);
    next.set("page", String(targetPage));
    return `/shop?${next.toString()}`;
  }

  const headingTitle = activeDeptMeta
    ? activeDeptMeta.title
    : params.q
      ? `Search: "${params.q}"`
      : "All Catalogue Pieces";

  return (
    <div className="auren-container auren-page-py">
      {/* Breadcrumbs */}
      <nav
        aria-label="Breadcrumb"
        data-testid="shop-breadcrumbs"
        className="mb-5 flex flex-wrap items-center gap-2 text-[11px] uppercase tracking-[0.16em] text-[#888780]"
      >
        <Link href="/shop" className="hover:text-[#111111]">
          Shop
        </Link>
        {activeDeptMeta ? (
          <>
            <span>/</span>
            <Link
              href={`/shop?department=${activeDeptMeta.slug}`}
              className={!activeCategory ? "text-[#111111]" : "hover:text-[#111111]"}
            >
              {activeDeptMeta.name}
            </Link>
          </>
        ) : (
          <>
            <span>/</span>
            <span className="text-[#111111]">
              {params.q ? "Search" : "All Pieces"}
            </span>
          </>
        )}
        {activeCategoryDisplay ? (
          <>
            <span>/</span>
            <span className="text-[#111111]">{activeCategoryDisplay}</span>
          </>
        ) : null}
      </nav>

      {/* Department Header & Editorial Intro */}
      <div className="mb-6">
        <h1 className="auren-h1 font-medium text-[#111111]">{headingTitle}</h1>
        {activeDeptMeta ? (
          <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[#252522]">
            {activeDeptMeta.description}
          </p>
        ) : null}
      </div>

      {/* Department Subcategory Navigation (strictly scoped to active department) */}
      {activeDeptMeta ? (
        <nav
          aria-label={`${activeDeptMeta.name} subcategories`}
          data-testid="department-subcategories"
          className="mb-6 flex flex-wrap items-center gap-2 sm:gap-2.5"
        >
          <Link
            href={`/shop?department=${activeDeptMeta.slug}`}
            data-testid="subcategory-view-all"
            className={`border px-3.5 py-2 text-xs uppercase tracking-[0.14em] transition-colors ${
              !activeCategory
                ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                : "border-[#252522]/20 text-[#252522] hover:border-[#111111]"
            }`}
          >
            View All ({departmentTotal})
          </Link>
          {categories.map((cat) => {
            const label = SUBCATEGORY_LABEL_OVERRIDES[cat.slug] || cat.name;
            const active = activeCategory === cat.slug;
            return (
              <Link
                key={cat.id}
                href={`/shop?department=${activeDeptMeta.slug}&category=${encodeURIComponent(cat.slug)}`}
                data-testid={`subcategory-tab-${cat.slug}`}
                className={`border px-3.5 py-2 text-xs uppercase tracking-[0.14em] transition-colors ${
                  active
                    ? "border-[#111111] bg-[#111111] text-[#F7F6F3]"
                    : "border-[#252522]/20 text-[#252522] hover:border-[#111111]"
                }`}
              >
                {label} ({cat.product_count})
              </Link>
            );
          })}
        </nav>
      ) : null}

      {/* Preserve Customised Essentials & Atelier Bespoke links inside AUREN Form */}
      {activeDepartment === "form" ? (
        <div
          data-testid="form-services-callout"
          className="mb-6 flex flex-col gap-3 border border-[#EAE8E2] bg-[#EAE8E2]/35 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
        >
          <p className="text-xs text-[#252522]">
            Looking for made-to-order Customised Essentials or Atelier Bespoke tailoring?
          </p>
          <div className="flex flex-wrap gap-2.5">
            <Link
              href="/form"
              className="border border-[#111111] px-3.5 py-1.5 text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111] hover:bg-[#111111] hover:text-[#F7F6F3]"
            >
              Customised Essentials
            </Link>
            <Link
              href="/bespoke"
              className="border border-[#252522]/30 px-3.5 py-1.5 text-[11px] font-medium uppercase tracking-[0.14em] text-[#252522] hover:border-[#111111]"
            >
              Atelier Bespoke
            </Link>
          </div>
        </div>
      ) : null}

      <Suspense fallback={null}>
        <ProductFilters
          categories={categories}
          total={productsData.total}
          hideCategoryFilter={Boolean(activeDeptMeta)}
        />
      </Suspense>

      {errorMsg ? (
        <div className="mt-10 border border-[#792F36]/30 bg-[#792F36]/10 p-6 text-xs text-[#792F36]">
          {errorMsg}
        </div>
      ) : productsData.items.length === 0 ? (
        <div className="py-20 text-center">
          <p className="text-sm font-medium text-[#252522]">
            No pieces match your selected filters.
          </p>
          <Link
            href={activeDeptMeta ? `/shop?department=${activeDeptMeta.slug}` : "/shop"}
            className="mt-4 inline-block border border-[#252522] px-5 py-2.5 text-xs uppercase tracking-[0.14em] text-[#111111] hover:bg-[#111111] hover:text-[#F7F6F3]"
          >
            Reset Filters
          </Link>
        </div>
      ) : (
        <>
          <GroupedProductCatalog products={productsData.items} />

          {productsData.total_pages > 1 ? (
            <div className="mt-14 flex items-center justify-center gap-4 border-t border-[#EAE8E2] pt-8 text-xs uppercase tracking-[0.14em]">
              {page > 1 ? (
                <Link
                  href={pageHref(page - 1)}
                  className="border border-[#252522]/30 px-4 py-2 text-[#252522] hover:border-[#111111]"
                >
                  Previous
                </Link>
              ) : null}
              <span className="text-[#888780]">
                Page {productsData.page} of {productsData.total_pages}
              </span>
              {page < productsData.total_pages ? (
                <Link
                  href={pageHref(page + 1)}
                  className="border border-[#252522]/30 px-4 py-2 text-[#252522] hover:border-[#111111]"
                >
                  Next
                </Link>
              ) : null}
            </div>
          ) : null}
        </>
      )}

      <StylistRecommendationSection department={activeDepartment} category={activeCategory} />
    </div>
  );
}
