"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import { commerceApi } from "@/lib/api-client";
import type { PersonalisationProfile } from "@/types/commerce";

interface ColourNotesPanelProps {
  selectedColor: string;
  availableColors: string[];
  onSelectColor?: (color: string) => void;
}

export function ColourNotesPanel({
  selectedColor,
  availableColors,
  onSelectColor,
}: ColourNotesPanelProps) {
  const [profile, setProfile] = useState<PersonalisationProfile | null>(null);

  useEffect(() => {
    let active = true;
    commerceApi
      .getPersonalisationProfile()
      .then((p) => {
        if (active) setProfile(p);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const preferred = (profile?.preferred_colors || []).map((c) => c.toLowerCase());
  const excluded = (profile?.excluded_colors || []).map((c) => c.toLowerCase());
  const currentLower = selectedColor.toLowerCase();

  const isPreferred = preferred.some((c) => currentLower.includes(c) || c.includes(currentLower));
  const isExcluded = excluded.some((c) => currentLower.includes(c) || c.includes(currentLower));

  const alternatives = availableColors.filter(
    (c) => c.toLowerCase() !== currentLower && !excluded.includes(c.toLowerCase())
  );

  const note = isExcluded
    ? `${selectedColor} is listed under your excluded colours in Profile Preferences.`
    : isPreferred
      ? `${selectedColor} aligns with your saved colour preferences.`
      : profile
        ? `${selectedColor} is a versatile palette tone outside your excluded colours.`
        : `${selectedColor} is curated within AUREN's warm neutral & tonal wardrobe palette.`;

  return (
    <div
      data-testid="pdp-colour-notes"
      className="border border-[#EAE8E2] bg-[#FAF8F4]/70 p-4 space-y-2.5 text-xs"
    >
      <div className="flex items-center justify-between gap-2">
        <p className="text-[10px] font-medium uppercase tracking-[0.16em] text-[#888780]">
          Colour Notes
        </p>
        <Link
          href="/account/preferences"
          className="text-[10px] uppercase tracking-[0.12em] text-[#5C5952] underline underline-offset-4 hover:text-[#111111]"
        >
          Colour Preferences
        </Link>
      </div>
      <p className="leading-relaxed text-[#252522]">{note}</p>
      {alternatives.length > 0 ? (
        <div className="flex flex-wrap items-center gap-2 pt-1">
          <span className="text-[10px] uppercase tracking-[0.12em] text-[#888780]">
            Alternatives:
          </span>
          {alternatives.map((alt) => (
            <button
              key={alt}
              type="button"
              onClick={() => onSelectColor?.(alt)}
              className="border border-[#252522]/25 bg-white px-2 py-0.5 text-[10px] uppercase tracking-[0.1em] text-[#252522] hover:border-[#111111]"
            >
              {alt}
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}
