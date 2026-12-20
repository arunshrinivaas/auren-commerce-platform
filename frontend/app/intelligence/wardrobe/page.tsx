import type { Metadata } from "next";
import React from "react";

import { WardrobeWalkInCloset } from "@/components/intelligence/WardrobeWalkInCloset";

export const metadata: Metadata = {
  title: "My Wardrobe | AUREN Intelligence",
  description:
    "Your private AUREN walk-in closet for organising personal garments, verified AUREN pieces, and outfit collections.",
};

export default function DigitalWardrobePage() {
  return <WardrobeWalkInCloset />;
}
