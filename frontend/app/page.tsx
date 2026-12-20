import { ArrowRight } from "lucide-react";
import Link from "next/link";
import React from "react";

import { StylistRecommendationSection } from "@/components/intelligence/native/StylistRecommendationSection";

import { ProductCard } from "@/components/product/ProductCard";
import { MediaFrame } from "@/components/shared/MediaFrame";
import {
  getCollectionHeroImage,
  HERO_CAMPAIGN_IMAGE,
} from "@/lib/media-assets";
import {
  fetchCategories,
  fetchCollections,
  fetchProducts,
} from "@/lib/server-api";
import type { Category, Collection, ProductListItem } from "@/types/commerce";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  let categories: Category[] = [];
  let collections: Collection[] = [];
  let newArrivals: ProductListItem[] = [];
  let apiError = false;

  try {
    const [cats, cols, prods] = await Promise.all([
      fetchCategories(),
      fetchCollections(),
      fetchProducts({ new_arrival: true, page_size: 4 }),
    ]);
    categories = cats;
    collections = cols;
    newArrivals = prods.items;
  } catch {
    apiError = true;
  }

  const featuredCollection =
    collections.find((c) => c.is_featured) || collections[0] || null;

  return (
    <div>
      {/* Full-Width Menswear Editorial Hero */}
      <section className="border-b border-[#EAE8E2]">
        <div className="auren-container grid grid-cols-1 lg:grid-cols-12">
          <div className="flex flex-col justify-between py-[clamp(2.5rem,5vw,5rem)] lg:col-span-5 lg:pr-[clamp(1.5rem,3vw,3.5rem)]">
            <div>
              <p className="text-[11px] uppercase tracking-[0.22em] text-[#888780]">
                Autumn / Winter — Contemporary Menswear
              </p>
              <h1 className="mt-5 auren-display font-medium text-[#111111]">
                Form.
                <br />
                Function.
                <br />
                Identity.
              </h1>
              <p className="mt-6 max-w-md text-sm leading-relaxed text-[#252522]">
                Architectural silhouettes, dry-hand natural textiles, and
                unhurried tailoring designed as a cohesive daily uniform.
              </p>
            </div>

            <div className="mt-10 flex flex-wrap gap-4">
              <Link
                href="/new-arrivals"
                className="inline-flex items-center gap-2 border border-[#111111] bg-[#111111] px-6 py-3.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
              >
                <span>New Arrivals</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <Link
                href="/collections"
                className="inline-flex items-center border border-[#252522] px-6 py-3.5 text-xs font-medium uppercase tracking-[0.16em] text-[#111111] transition-colors hover:bg-[#EAE8E2]"
              >
                Explore Collections
              </Link>
            </div>
          </div>

          <div className="border-t border-[#EAE8E2] lg:col-span-7 lg:border-t-0 lg:border-l">
            <MediaFrame
              imagePath={HERO_CAMPAIGN_IMAGE}
              alt="AUREN Autumn Winter Menswear Editorial — Unlined Stone Mac and Pleated Wool Trouser"
              label="Architectural Tailoring"
              sublabel="Unlined Outerwear & Pleated Wool"
              aspectClass="auren-hero-frame"
              className="border-0"
              priority
            />
          </div>
        </div>
      </section>

      {apiError ? (
        <section className="auren-container py-10">
          <div className="border border-[#EAE8E2] bg-[#EAE8E2]/40 p-6 text-xs text-[#252522]">
            Live catalogue data is currently unavailable. Ensure the AUREN
            commerce backend is running to browse products.
          </div>
        </section>
      ) : null}

      {/* New Arrivals Grid */}
      {newArrivals.length > 0 ? (
        <section className="auren-container auren-section">
          <div className="flex items-end justify-between border-b border-[#EAE8E2] pb-4">
            <div>
              <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
                Seasonal Drop
              </p>
              <h2 className="mt-1.5 auren-h2 font-medium text-[#111111]">
                New Arrivals
              </h2>
            </div>
            <Link
              href="/new-arrivals"
              className="text-xs font-medium uppercase tracking-[0.14em] text-[#252522] hover:text-[#792F36]"
            >
              View All
            </Link>
          </div>

          <div className="mt-8 auren-product-grid-4">
            {newArrivals.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        </section>
      ) : null}

      {/* Featured Collection Asymmetric Split */}
      {featuredCollection ? (
        <section className="border-y border-[#EAE8E2] bg-[#EAE8E2]/35">
          <div className="auren-container auren-section grid grid-cols-1 items-center gap-[clamp(2rem,4vw,4rem)] lg:grid-cols-12">
            <div className="lg:col-span-6">
              <MediaFrame
                imagePath={getCollectionHeroImage(
                  featuredCollection.slug,
                  featuredCollection.hero_image_path
                )}
                alt={featuredCollection.name}
                label={featuredCollection.name}
                sublabel={featuredCollection.subtitle}
                aspectClass="aspect-[4/5]"
              />
            </div>
            <div className="lg:col-span-6 lg:pl-[clamp(0rem,2.5vw,2.5rem)]">
              <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
                Featured Collection
              </p>
              <h2 className="mt-3 auren-h1 font-medium text-[#111111]">
                {featuredCollection.name}
              </h2>
              <p className="mt-2 text-sm text-[#888780]">
                {featuredCollection.subtitle}
              </p>
              <p className="mt-6 max-w-md text-sm leading-relaxed text-[#252522]">
                {featuredCollection.editorial_copy}
              </p>
              <Link
                href={`/collections/${featuredCollection.slug}`}
                className="mt-8 inline-flex items-center gap-2 border border-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-[#F7F6F3]"
              >
                <span>View Collection</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        </section>
      ) : null}

      {/* Category Showcase */}
      {categories.length > 0 ? (
        <section className="auren-container auren-section">
          <div className="flex items-end justify-between border-b border-[#EAE8E2] pb-4">
            <div>
              <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
                Wardrobe Architecture
              </p>
              <h2 className="mt-1.5 auren-h2 font-medium text-[#111111]">
                Shop by Category
              </h2>
            </div>
            <Link
              href="/shop"
              className="text-xs font-medium uppercase tracking-[0.14em] text-[#252522] hover:text-[#792F36]"
            >
              Shop All
            </Link>
          </div>

          <div className="mt-8 grid grid-cols-1 divide-y divide-[#EAE8E2] border-y border-[#EAE8E2] sm:grid-cols-2 sm:divide-y-0 sm:gap-px sm:bg-[#EAE8E2] lg:grid-cols-4">
            {categories.map((cat) => (
              <Link
                key={cat.id}
                href={`/category/${cat.slug}`}
                className="group flex flex-col justify-between bg-[#F7F6F3] p-6 transition-colors hover:bg-[#EAE8E2]/45"
              >
                <div>
                  <span className="text-[10px] uppercase tracking-[0.18em] text-[#888780]">
                    {cat.product_count} {cat.product_count === 1 ? "Piece" : "Pieces"}
                  </span>
                  <h3 className="mt-2 text-lg font-medium text-[#111111] group-hover:underline">
                    {cat.name}
                  </h3>
                  <p className="mt-2 text-xs leading-relaxed text-[#888780]">
                    {cat.description}
                  </p>
                </div>
                <span className="mt-6 inline-flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-[0.14em] text-[#252522]">
                  Explore <ArrowRight className="h-3 w-3" />
                </span>
              </Link>
            ))}
          </div>
        </section>
      ) : null}

      <div className="auren-container pb-12">
        <StylistRecommendationSection />
      </div>

      {/* Brand Philosophy Section */}
      <section className="border-t border-[#EAE8E2] bg-[#F7F6F3]">
        <div className="auren-container auren-section grid grid-cols-1 gap-[clamp(2rem,4vw,3.5rem)] lg:grid-cols-12">
          <div className="lg:col-span-4">
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              House Philosophy
            </p>
            <h2 className="mt-2 auren-h2 font-medium text-[#111111]">
              Restraint as Structure
            </h2>
          </div>
          <div className="grid grid-cols-1 gap-8 sm:grid-cols-2 lg:col-span-8">
            <p className="text-sm leading-relaxed text-[#252522]">
              AUREN approaches menswear as quiet industrial design. Every seam,
              pocket placement, and fabric weight is resolved for balance and
              longevity rather than seasonal ornament.
            </p>
            <div>
              <p className="text-sm leading-relaxed text-[#252522]">
                From 280 gsm organic jersey to unlined water-repellent gabardine,
                our garments are cut to move effortlessly across climates and
                settings.
              </p>
              <Link
                href="/our-story"
                className="mt-5 inline-block text-xs font-medium uppercase tracking-[0.14em] text-[#111111] underline hover:text-[#792F36]"
              >
                Read Our Story
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
