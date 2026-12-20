import type { Metadata } from "next";
import React from "react";

import { WardrobeStylistBar } from "@/components/intelligence/native/WardrobeStylistBar";
import { WardrobeWalkInCloset } from "@/components/intelligence/WardrobeWalkInCloset";

export const metadata: Metadata = {
  title: "My Wardrobe | AUREN Account",
  description:
    "Organise your AUREN wardrobe, style outfits for occasions, and visualise combinations.",
};

export default function AccountWardrobePage() {
  return (
    <div>
      <WardrobeStylistBar />
      <WardrobeWalkInCloset />
    </div>
  );
}
