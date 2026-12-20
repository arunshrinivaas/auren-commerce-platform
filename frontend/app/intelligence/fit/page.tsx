import type { Metadata } from "next";
import React from "react";

import { FitIntelligenceWorkspace } from "@/components/intelligence/FitIntelligenceWorkspace";

export const metadata: Metadata = {
  title: "Fit Intelligence | AUREN Intelligence",
  description:
    "Personalised size recommendations and Premium Custom Fit tailoring powered by your encrypted measurement profile.",
};

export default function FitIntelligencePage() {
  return <FitIntelligenceWorkspace />;
}
