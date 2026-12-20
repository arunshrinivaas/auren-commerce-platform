import { ArrowRight } from "lucide-react";
import Link from "next/link";
import React from "react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import { getCollectionHeroImage } from "@/lib/media-assets";
import { fetchCollections } from "@/lib/server-api";

export const dynamic = "force-dynamic";

export default async function CollectionsPage() {
  const collections = await fetchCollections().catch(() => []);

  return (
    <div className="auren-container auren-page-py">
      <div className="border-b border-[#EAE8E2] pb-8">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          Editorial Lookbooks
        </p>
        <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
          Collections
        </h1>
      </div>

      {collections.length === 0 ? (
        <p className="py-16 text-center text-sm text-[#888780]">
          Collections are currently unavailable.
        </p>
      ) : (
        <div className="mt-12 space-y-16">
          {collections.map((collection, idx) => (
            <article
              key={collection.id}
              className="grid grid-cols-1 items-center gap-[clamp(2rem,4vw,3.5rem)] border-b border-[#EAE8E2] pb-16 lg:grid-cols-12"
            >
              <div
                className={
                  idx % 2 === 1 ? "lg:col-span-6 lg:order-2" : "lg:col-span-6"
                }
              >
                <MediaFrame
                  imagePath={getCollectionHeroImage(
                    collection.slug,
                    collection.hero_image_path
                  )}
                  alt={collection.name}
                  label={collection.name}
                  sublabel={collection.subtitle}
                  aspectClass="aspect-[4/5]"
                />
              </div>
              <div
                className={
                  idx % 2 === 1
                    ? "lg:col-span-6 lg:order-1 lg:pr-10"
                    : "lg:col-span-6 lg:pl-10"
                }
              >
                <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
                  Collection 0{idx + 1}
                </p>
                <h2 className="mt-2 text-2xl font-medium text-[#111111] sm:text-3xl">
                  {collection.name}
                </h2>
                <p className="mt-2 text-sm text-[#888780]">
                  {collection.subtitle}
                </p>
                <p className="mt-6 max-w-md text-sm leading-relaxed text-[#252522]">
                  {collection.editorial_copy}
                </p>
                <Link
                  href={`/collections/${collection.slug}`}
                  className="mt-8 inline-flex items-center gap-2 border border-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-[#F7F6F3]"
                >
                  <span>Explore {collection.name}</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
