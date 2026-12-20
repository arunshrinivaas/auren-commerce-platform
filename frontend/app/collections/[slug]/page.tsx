import Link from "next/link";
import { notFound } from "next/navigation";
import React from "react";

import { GroupedProductCatalog } from "@/components/product/GroupedProductCatalog";
import { BackendApiError, fetchCollectionBySlug } from "@/lib/server-api";

export const dynamic = "force-dynamic";

interface CollectionDetailPageProps {
  params: Promise<{ slug: string }>;
}

export default async function CollectionDetailPage({
  params,
}: CollectionDetailPageProps) {
  const { slug } = await params;

  let detail;
  try {
    detail = await fetchCollectionBySlug(slug);
  } catch (err) {
    if (err instanceof BackendApiError && err.status === 404) {
      notFound();
    }
    throw err;
  }

  const { collection, products } = detail;

  return (
    <div className="auren-container auren-page-py">
      <div className="border-b border-[#EAE8E2] pb-10">
        <Link
          href="/collections"
          className="text-[11px] uppercase tracking-[0.16em] text-[#888780] hover:text-[#111111]"
        >
          ← All Collections
        </Link>
        <h1 className="mt-4 auren-h1 font-medium text-[#111111]">
          {collection.name}
        </h1>
        <p className="mt-2 text-sm text-[#888780]">{collection.subtitle}</p>
        <p className="mt-5 max-w-2xl text-sm leading-relaxed text-[#252522]">
          {collection.editorial_copy}
        </p>
      </div>

      <GroupedProductCatalog products={products} />
    </div>
  );
}
