"use client";

import Link from "next/link";
import React from "react";

export function Footer() {
  return (
    <footer className="mt-auto border-t border-[#EAE8E2] bg-[#F7F6F3] text-[#252522]">
        <div className="auren-container py-[clamp(2.5rem,4vw,4rem)]">
          <div className="grid grid-cols-1 gap-[clamp(1.75rem,3vw,3rem)] sm:grid-cols-2 lg:grid-cols-4">
            <div className="md:col-span-1">
              <p className="text-base font-semibold tracking-[0.28em] text-[#111111] uppercase">
                AUREN
              </p>
              <p className="mt-3 text-xs uppercase tracking-[0.18em] text-[#888780]">
                Form. Function. Identity.
              </p>
              <p className="mt-4 text-xs leading-relaxed text-[#888780] max-w-xs">
                Contemporary menswear shaped around architectural proportion,
                considered textiles, and enduring daily utility.
              </p>
            </div>

            <div>
              <h3 className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#111111]">
                Catalogue
              </h3>
              <ul className="mt-4 space-y-2.5 text-xs text-[#252522]">
                <li>
                  <Link href="/new-arrivals" className="hover:text-[#792F36]">
                    New Arrivals
                  </Link>
                </li>
                <li>
                  <Link href="/shop" className="hover:text-[#792F36]">
                    Shop All
                  </Link>
                </li>
                <li>
                  <Link href="/form" className="hover:text-[#792F36]">
                    AUREN Form
                  </Link>
                </li>
                <li>
                  <Link href="/collections" className="hover:text-[#792F36]">
                    Collections
                  </Link>
                </li>
                <li>
                  <Link href="/category/outerwear" className="hover:text-[#792F36]">
                    Outerwear
                  </Link>
                </li>
                <li>
                  <Link href="/category/trousers" className="hover:text-[#792F36]">
                    Trousers
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#111111]">
                House &amp; Services
              </h3>
              <ul className="mt-4 space-y-2.5 text-xs text-[#252522]">
                <li>
                  <Link href="/our-story" className="hover:text-[#792F36]">
                    Our Story
                  </Link>
                </li>
                <li>
                  <Link href="/account/wardrobe" className="hover:text-[#792F36]">
                    My Wardrobe
                  </Link>
                </li>
                <li>
                  <Link href="/account/orders" className="hover:text-[#792F36]">
                    Orders &amp; Care
                  </Link>
                </li>
                <li>
                  <Link href="/wishlist" className="hover:text-[#792F36]">
                    Wishlist
                  </Link>
                </li>
                <li>
                  <Link href="/contact" className="hover:text-[#792F36]">
                    Contact &amp; Atelier
                  </Link>
                </li>
                <li>
                  <Link href="/account" className="hover:text-[#792F36]">
                    Customer Account
                  </Link>
                </li>
                <li>
                  <Link href="/cart" className="hover:text-[#792F36]">
                    Shopping Bag
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#111111]">
                Client Assistance
              </h3>
              <p className="mt-4 text-xs leading-relaxed text-[#888780]">
                Complimentary shipping on orders above ₹2,999 across India.
              </p>
              <Link
                href="/intelligence/fit"
                className="mt-4 inline-block border border-[#252522] px-4 py-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-[#F7F6F3]"
              >
                Personal Fit &amp; Style Studio
              </Link>
            </div>
          </div>

          <div className="mt-12 flex flex-col items-start justify-between gap-4 border-t border-[#EAE8E2] pb-12 pt-6 text-[11px] text-[#888780] sm:flex-row sm:items-center sm:pb-6">
            <p>© {new Date().getFullYear()} AUREN Menswear. All rights reserved.</p>
            <p className="uppercase tracking-[0.14em]">INR · Private Client Storefront</p>
          </div>
        </div>
      </footer>
  );
}
