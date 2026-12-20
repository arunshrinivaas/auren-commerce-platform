import type { Metadata } from "next";
import React from "react";

import { OutfitVisualizerWorkspace } from "@/components/intelligence/OutfitVisualizerWorkspace";

export const metadata: Metadata = {
  title: "Outfit Studio | AUREN Intelligence",
  description:
    "Compose and visualise outfits combining AUREN catalogue pieces, Digital Wardrobe items, and Personal Stylist looks.",
};

export default function OutfitVisualizerPage() {
  return <OutfitVisualizerWorkspace />;
}
