import Link from "next/link";
import { notFound } from "next/navigation";
import React from "react";

import { ProductDetailView } from "@/components/product/ProductDetailView";
import { ReviewsAndQuestions } from "@/components/reviews/ReviewsAndQuestions";
import {
  BackendApiError,
  fetchProductBySlug,
  fetchProductReviews,
} from "@/lib/server-api";

export const dynamic = "force-dynamic";

interface ProductPageProps {
  params: Promise<{ slug: string }>;
}

export default async function ProductDetailPage({ params }: ProductPageProps) {
  const { slug } = await params;

  let product;
  try {
    product = await fetchProductBySlug(slug);
  } catch (err) {
    if (err instanceof BackendApiError && err.status === 404) {
      notFound();
    }
    throw err;
  }
  const initialReviewSummary = await fetchProductReviews(slug);

  return (
    <div className="auren-container auren-page-py">
      <nav aria-label="Breadcrumb" className="mb-6 sm:mb-8 text-[11px] uppercase tracking-[0.16em] text-[#888780]">
        <Link href="/shop" className="hover:text-[#111111]">
          Shop
        </Link>
        <span className="mx-2">/</span>
        <Link
          href={`/category/${product.category_slug}`}
          className="hover:text-[#111111]"
        >
          {product.category_name}
        </Link>
        <span className="mx-2">/</span>
        <span className="text-[#111111]">{product.name}</span>
      </nav>

      <ProductDetailView product={product} />

      {/* Integrated Reviews & Questions Section */}
      <ReviewsAndQuestions
        productName={product.name}
        productSlug={product.slug}
        isComingSoon={Boolean(product.is_coming_soon)}
        reviewSummary={initialReviewSummary}
      />
    </div>
  );
}
