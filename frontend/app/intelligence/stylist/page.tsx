import type { Metadata } from "next";
import React from "react";

import { PersonalStylistWorkspace } from "@/components/intelligence/PersonalStylistWorkspace";

export const metadata: Metadata = {
  title: "Personal Stylist | AUREN Intelligence",
  description:
    "Wardrobe-first outfit curation combining your private Digital Wardrobe with verified in-stock AUREN pieces.",
};

export default function PersonalStylistPage() {
  return <PersonalStylistWorkspace />;
}
