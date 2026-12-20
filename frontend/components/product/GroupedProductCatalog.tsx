import React from "react";

import { ProductCard } from "@/components/product/ProductCard";
import type { ProductListItem } from "@/types/commerce";

interface GroupedProductCatalogProps {
  products: ProductListItem[];
}

export function isProductImageReady(product: ProductListItem): boolean {
  if (product.image_readiness) {
    return product.image_readiness === "READY";
  }
  return Boolean(product.primary_image?.image_path);
}

export function GroupedProductCatalog({ products }: GroupedProductCatalogProps) {
  const readyProducts = products.filter(isProductImageReady);
  const comingSoonProducts = products.filter((product) => !isProductImageReady(product));

  return (
    <>
      {readyProducts.length > 0 ? (
        <section
          aria-labelledby="collection-ready-heading"
          data-testid="section-the-collection"
          className="mt-10"
        >
          <div className="flex flex-col gap-1 border-b border-[#EAE8E2] pb-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2
                id="collection-ready-heading"
                className="text-lg font-medium tracking-[-0.01em] text-[#111111]"
              >
                The Collection
              </h2>
              <p className="mt-1 text-xs text-[#888780]">
                Considered pieces, ready to discover.
              </p>
            </div>
            <span className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
              {readyProducts.length} {readyProducts.length === 1 ? "Piece" : "Pieces"}
            </span>
          </div>
          <div className="mt-8 auren-product-grid">
            {readyProducts.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        </section>
      ) : null}

      {comingSoonProducts.length > 0 ? (
        <section
          aria-labelledby="collection-coming-soon-heading"
          data-testid="section-coming-soon"
          className={
            readyProducts.length > 0
              ? "mt-16 border-t border-[#EAE8E2] pt-12"
              : "mt-10"
          }
        >
          <div className="flex flex-col gap-1 border-b border-[#EAE8E2] pb-4 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2
                id="collection-coming-soon-heading"
                className="text-lg font-medium tracking-[-0.01em] text-[#111111]"
              >
                Coming Soon
              </h2>
              <p className="mt-1 text-xs text-[#888780]">
                More from AUREN, arriving in the collection.
              </p>
            </div>
            <span className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
              {comingSoonProducts.length}{" "}
              {comingSoonProducts.length === 1 ? "Piece" : "Pieces"}
            </span>
          </div>
          <div className="mt-8 auren-product-grid">
            {comingSoonProducts.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        </section>
      ) : null}
    </>
  );
}
