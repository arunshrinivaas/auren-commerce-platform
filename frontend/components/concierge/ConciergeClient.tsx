"use client";

import Link from "next/link";
import React from "react";

const INTELLIGENCE_SURFACES = [
  {
    title: "Fit Intelligence & Camera Capture",
    description:
      "Guided video proportion calibration, confidence-gated sizing, and deterministic garment compatibility.",
    href: "/intelligence/fit",
    cta: "Open Fit Studio",
  },
  {
    title: "3D Virtual Try-On",
    description:
      "Experimental Digital Human proportion preview paired with deterministic size guidance.",
    href: "/intelligence/tryon",
    cta: "Open 3D Try-On",
  },
  {
    title: "Digital Wardrobe",
    description:
      "Organise owned garments and view automatic outfit pairings across the AUREN catalogue.",
    href: "/intelligence/wardrobe",
    cta: "Open Wardrobe",
  },
  {
    title: "Personal Stylist",
    description:
      "Occasion-led outfit composition grounded in your wardrobe and saved preferences.",
    href: "/intelligence/stylist",
    cta: "Open Stylist",
  },
  {
    title: "Post-Purchase Care",
    description:
      "Verified garment fabric care, maintenance schedules, and aftercare guidance.",
    href: "/intelligence/care",
    cta: "Open Care Guide",
  },
  {
    title: "Profile & Colour Preferences",
    description:
      "Manage encrypted measurements, consent flags, and colour preferences.",
    href: "/account/preferences",
    cta: "Manage Profile",
  },
];

export function ConciergeClient() {
  return (
    <div className="auren-container auren-page-py space-y-8">
      <div className="border-b border-[#EAE8E2] pb-6">
        <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
          AUREN Intelligence
        </p>
        <h1 className="mt-2 font-serif text-3xl text-[#111111]">
          Contextual Fit, Wardrobe &amp; Styling Studios
        </h1>
        <p className="mt-2 max-w-2xl text-xs leading-relaxed text-[#5C5952]">
          AUREN delivers fit, colour, wardrobe, and care intelligence directly
          within each dedicated studio and product page.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
        {INTELLIGENCE_SURFACES.map((item) => (
          <div
            key={item.href}
            className="flex flex-col justify-between border border-[#EAE8E2] bg-white p-6 space-y-4"
          >
            <div className="space-y-2">
              <h2 className="font-serif text-xl text-[#111111]">{item.title}</h2>
              <p className="text-xs leading-relaxed text-[#5C5952]">
                {item.description}
              </p>
            </div>
            <Link
              href={item.href}
              className="inline-block w-fit border border-[#111111] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-white"
            >
              {item.cta}
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}
