import Link from "next/link";
import React from "react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import { ATELIER_STORY_IMAGE } from "@/lib/media-assets";

export default function OurStoryPage() {
  return (
    <div className="auren-container auren-page-py">
      <div className="grid grid-cols-1 gap-[clamp(2rem,4vw,3.5rem)] lg:grid-cols-12">
        <div className="lg:col-span-6">
          <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
            Our Story
          </p>
          <h1 className="mt-3 auren-display font-medium text-[#111111]">
            Form. Function. Identity.
          </h1>
          <p className="mt-6 text-sm leading-relaxed text-[#252522]">
            AUREN was founded around a singular premise: contemporary menswear
            should feel calm, architectural, and unhurried. Rather than chasing
            fleeting seasonal graphics, we build garments defined by proportion,
            material honesty, and quiet precision.
          </p>
          <p className="mt-4 text-sm leading-relaxed text-[#252522]">
            Each silhouette begins with fabric behavior—high-twist cotton
            poplin, 280 gsm organic jersey, dry-hand virgin wool, and compact
            water-repellent gabardine. Seams are pared back, hardware is kept
            minimal, and palettes remain grounded in warm white, stone, charcoal,
            and deep oxblood.
          </p>
          <div className="mt-8 flex gap-4">
            <Link
              href="/collections"
              className="border border-[#111111] bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3]"
            >
              View Collections
            </Link>
            <Link
              href="/contact"
              className="border border-[#252522] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#111111]"
            >
              Contact Atelier
            </Link>
          </div>
        </div>

        <div className="lg:col-span-6">
          <MediaFrame
            imagePath={ATELIER_STORY_IMAGE}
            alt="AUREN Atelier Architecture and Textiles"
            label="Atelier Study"
            sublabel="Material, Proportion & Longevity"
            aspectClass="aspect-[4/5]"
          />
        </div>
      </div>
    </div>
  );
}
