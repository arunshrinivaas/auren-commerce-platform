import type { Metadata } from "next";
import React from "react";

import { ComparePageClient } from "@/components/discovery/ComparePageClient";

export const metadata: Metadata = {
  title: "Compare Products — AUREN",
  description:
    "Side-by-side category-aware specification comparison across AUREN garments, footwear, Form, Rituals, and accessories.",
};

export default function ComparePage() {
  return <ComparePageClient />;
}
