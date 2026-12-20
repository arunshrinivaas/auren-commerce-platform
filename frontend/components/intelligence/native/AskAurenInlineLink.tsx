"use client";

import Link from "next/link";
import React from "react";

export function AskAurenInlineLink({
  label = "Open Fit & Wardrobe Intelligence",
}: {
  label?: string;
}) {
  return (
    <Link
      href="/intelligence/fit"
      className="mt-2 inline-block text-[11px] uppercase tracking-[0.14em] text-[#252522] underline underline-offset-4 hover:text-[#111111]"
    >
      {label}
    </Link>
  );
}
