import type { Metadata } from "next";
import React, { Suspense } from "react";

import { VirtualTryOnWorkspace } from "@/components/tryon/VirtualTryOnWorkspace";

export const metadata: Metadata = {
  title: "3D Virtual Try-On | AUREN Intelligence",
  description:
    "Interactive 3D body-proportion and garment fit studio powered by your confirmed AUREN measurements.",
};

export default function VirtualTryOnPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-6xl px-6 py-14 text-xs uppercase tracking-[0.16em] text-[#5C5952]">
          Loading 3D Virtual Try-On Studio…
        </div>
      }
    >
      <VirtualTryOnWorkspace />
    </Suspense>
  );
}
