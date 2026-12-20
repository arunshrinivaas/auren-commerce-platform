import type { Metadata } from "next";
import React from "react";

import { ConciergeClient } from "@/components/concierge/ConciergeClient";

export const metadata: Metadata = {
  title: "AUREN Concierge — Grounded Shopping Advisory",
  description:
    "Ask about AUREN garments, fabrics, fit classifications, live availability, comparisons, and verified reviews.",
};

export default function ConciergePage() {
  return <ConciergeClient />;
}
