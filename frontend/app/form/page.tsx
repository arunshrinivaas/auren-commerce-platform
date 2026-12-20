import { ArrowRight } from "lucide-react";
import Link from "next/link";
import React from "react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import { formatINR } from "@/lib/format";
import { ATELIER_STORY_IMAGE } from "@/lib/media-assets";
import { fetchFormProducts } from "@/lib/server-api";
import type { FormProductSummary } from "@/types/commerce";

export const dynamic = "force-dynamic";

export default async function FormLandingPage() {
  let products: FormProductSummary[] = [];
  let apiError = false;

  try {
    products = await fetchFormProducts();
  } catch {
    apiError = true;
  }

  const customisedProducts = products.filter(
    (p) => p.fulfillment_mode === "CUSTOMISED_ESSENTIAL"
  );
  const bespokeProducts = products.filter(
    (p) => p.fulfillment_mode === "ATELIER_BESPOKE"
  );

  return (
    <div>
      {/* Editorial Hero */}
      <section className="border-b border-[#EAE8E2]">
        <div className="auren-container grid grid-cols-1 lg:grid-cols-12">
          <div className="flex flex-col justify-between py-[clamp(2.5rem,5vw,5rem)] lg:col-span-6 lg:pr-[clamp(1.5rem,3vw,3.5rem)]">
            <div>
              <p className="text-[11px] uppercase tracking-[0.22em] text-[#888780]">
                AUREN Form · Made-to-Order &amp; Bespoke
              </p>
              <h1 className="mt-5 auren-display font-medium text-[#111111]">
                Tailored to
                <br />
                Your Exact
                <br />
                Proportion.
              </h1>
              <p className="mt-6 max-w-md text-sm leading-relaxed text-[#252522]">
                Architectural underwear and foundational layers crafted to
                order—choosing between structured Customised Essentials or
                individually patterned Atelier Bespoke commissions.
              </p>
            </div>

            <div className="mt-10 flex flex-wrap gap-4">
              <a
                href="#customised-essentials"
                className="inline-flex items-center gap-2 border border-[#111111] bg-[#111111] px-6 py-3.5 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] transition-colors hover:bg-[#252522]"
              >
                <span>Customised Essentials</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </a>
              <a
                href="#atelier-bespoke"
                className="inline-flex items-center border border-[#252522] px-6 py-3.5 text-xs font-medium uppercase tracking-[0.16em] text-[#111111] transition-colors hover:bg-[#EAE8E2]"
              >
                Atelier Bespoke
              </a>
            </div>
          </div>

          <div className="border-t border-[#EAE8E2] lg:col-span-6 lg:border-t-0 lg:border-l">
            <MediaFrame
              imagePath={ATELIER_STORY_IMAGE}
              alt="AUREN Form Atelier Textiles and Pattern Craft"
              label="AUREN Form"
              sublabel="Customised Essentials & Atelier Bespoke"
              aspectClass="aspect-[4/3] lg:aspect-[16/11]"
              className="border-0"
              priority
            />
          </div>
        </div>
      </section>

      {/* Service Architecture Comparison */}
      <section className="auren-container auren-section border-b border-[#EAE8E2]">
        <div className="mb-10">
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Two Distinct Workflows
          </p>
          <h2 className="mt-2 auren-h2 font-medium text-[#111111]">
            Choose Your Commission Model
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
          {/* Customised Essentials */}
          <article
            id="customised-essentials"
            className="flex flex-col justify-between border border-[#EAE8E2] bg-[#F7F6F3] p-6 sm:p-10"
          >
            <div>
              <div className="flex items-center justify-between gap-2 text-[10px] uppercase tracking-[0.18em] text-[#888780]">
                <span>01 · Service Model</span>
                <span className="border border-[#252522]/20 px-2 py-0.5 text-[#252522]">
                  Standard &amp; Above
                </span>
              </div>
              <h3 className="mt-4 text-2xl font-medium text-[#111111]">
                Customised Essentials
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-[#252522]">
                Start from an engineered AUREN base pattern and tailor the
                textile, fit profile, seam construction, and finishing details to
                your measurements.
              </p>

              <ul className="mt-6 space-y-2.5 border-t border-[#EAE8E2] pt-5 text-xs text-[#252522]">
                <li>• Standard architectural base patterns</li>
                <li>• Customer-selected fabric &amp; material weights</li>
                <li>• Fit, construction, and finishing options</li>
                <li>• Encrypted measurement profile validation</li>
                <li>• Made-to-order manufacturing upon checkout</li>
              </ul>
            </div>

            <div className="mt-8 pt-4 border-t border-[#EAE8E2] flex items-center justify-between">
              <span className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
                {customisedProducts.length}{" "}
                {customisedProducts.length === 1 ? "Piece" : "Pieces"} Available
              </span>
              <a
                href="#form-catalogue"
                className="inline-flex items-center gap-1.5 text-xs font-medium uppercase tracking-[0.14em] text-[#111111] hover:text-[#792F36]"
              >
                <span>Browse Essentials</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </a>
            </div>
          </article>

          {/* Atelier Bespoke */}
          <article
            id="atelier-bespoke"
            className="flex flex-col justify-between border border-[#252522]/25 bg-[#EAE8E2]/35 p-6 sm:p-10"
          >
            <div>
              <div className="flex items-center justify-between gap-2 text-[10px] uppercase tracking-[0.18em] text-[#888780]">
                <span>02 · Service Model</span>
                <span className="border border-[#792F36]/40 bg-[#792F36]/10 px-2 py-0.5 text-[#792F36]">
                  Privé &amp; Atelier
                </span>
              </div>
              <h3 className="mt-4 text-2xl font-medium text-[#111111]">
                Atelier Bespoke
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-[#252522]">
                An individual pattern drafted from scratch with an AUREN master
                patternmaker—combining private consultation, revision sign-off,
                and handcrafted production.
              </p>

              <ul className="mt-6 space-y-2.5 border-t border-[#252522]/15 pt-5 text-xs text-[#252522]">
                <li>• Private consultation &amp; measurement validation</li>
                <li>• Individually developed bespoke pattern revisions</li>
                <li>• Exclusive textile &amp; hand-finishing access</li>
                <li>• Explicit customer pattern approval prior to checkout</li>
                <li>• Handcrafted atelier production</li>
              </ul>
            </div>

            <div className="mt-8 pt-4 border-t border-[#252522]/15 flex items-center justify-between">
              <span className="text-[11px] uppercase tracking-[0.14em] text-[#888780]">
                {bespokeProducts.length}{" "}
                {bespokeProducts.length === 1 ? "Service" : "Services"} Available
              </span>
              <a
                href="#form-catalogue"
                className="inline-flex items-center gap-1.5 text-xs font-medium uppercase tracking-[0.14em] text-[#111111] hover:text-[#792F36]"
              >
                <span>Explore Bespoke</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </a>
            </div>
          </article>
        </div>
      </section>

      {/* Live Form Catalogue */}
      <section id="form-catalogue" className="auren-container auren-section">
        <div className="flex items-end justify-between border-b border-[#EAE8E2] pb-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              Form Catalogue
            </p>
            <h2 className="mt-1.5 auren-h2 font-medium text-[#111111]">
              Available Form Pieces
            </h2>
          </div>
          <Link
            href="/account"
            className="text-xs font-medium uppercase tracking-[0.14em] text-[#252522] hover:text-[#792F36]"
          >
            Account &amp; Membership
          </Link>
        </div>

        {apiError ? (
          <div className="mt-8 border border-[#EAE8E2] bg-[#EAE8E2]/40 p-6 text-xs text-[#252522]">
            Live Form catalogue data is currently unavailable. Ensure the AUREN
            commerce backend is running.
          </div>
        ) : products.length === 0 ? (
          <div className="mt-8 border border-[#EAE8E2] bg-[#EAE8E2]/25 p-10 text-center">
            <p className="text-sm font-medium text-[#111111]">
              AUREN Form seasonal silhouettes are currently in curation review.
            </p>
            <p className="mx-auto mt-2 max-w-md text-xs leading-relaxed text-[#888780]">
              Approved Customised Essentials and Atelier Bespoke pieces appear
              here once released by our atelier curators. You may browse
              ready-to-wear Clothing or review your account in the meantime.
            </p>
            <div className="mt-6 flex flex-wrap justify-center gap-4">
              <Link
                href="/shop"
                className="border border-[#111111] bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F7F6F3] hover:bg-[#252522]"
              >
                Explore Clothing
              </Link>
              <Link
                href="/contact"
                className="border border-[#252522] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#111111] hover:bg-[#EAE8E2]"
              >
                Inquire with Atelier
              </Link>
            </div>
          </div>
        ) : (
          <div className="mt-8 auren-product-grid-4">
            {products.map((item) => (
              <Link
                key={item.id}
                href={`/form/${item.slug}`}
                className="group block border border-[#EAE8E2] bg-[#F7F6F3] transition-colors hover:border-[#252522]/40"
              >
                <MediaFrame
                  imagePath={item.primary_image_path}
                  alt={item.name}
                  label={
                    item.fulfillment_mode === "ATELIER_BESPOKE"
                      ? "Atelier Bespoke"
                      : "Customised Essential"
                  }
                  sublabel={item.name}
                  aspectClass="aspect-[3/4]"
                  className="border-0 border-b border-[#EAE8E2]"
                />
                <div className="p-4">
                  <p className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                    {item.fulfillment_mode === "ATELIER_BESPOKE"
                      ? "Atelier Bespoke"
                      : "Customised Essentials"}
                    {item.required_membership_tier !== "STANDARD"
                      ? ` · ${item.required_membership_tier}`
                      : ""}
                  </p>
                  <div className="mt-1.5 flex items-start justify-between gap-2">
                    <h3 className="text-sm font-medium text-[#111111] group-hover:text-[#792F36]">
                      {item.name}
                    </h3>
                    <span className="shrink-0 text-sm font-medium text-[#252522]">
                      {formatINR(item.price_paise)}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-[#888780] line-clamp-2">
                    {item.subtitle}
                  </p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Everyday Underwear */}
      <section className="border-t border-[#EAE8E2] bg-[#EAE8E2]/35">
        <div className="auren-container py-[clamp(2rem,4vw,3.5rem)] flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
              AUREN Form · Everyday Underwear
            </p>
            <h2 className="mt-1.5 text-lg font-medium text-[#111111]">
              Five Everyday Underwear &amp; Base Layer Silhouettes
            </h2>
            <p className="mt-1 text-xs text-[#252522] max-w-xl">
              Explore our Boxer Brief, Classic Woven Boxer, Everyday Trunk, Anatomical Brief, and Premium Cotton Undershirt silhouettes.
            </p>
          </div>
          <Link
            href="/shop?department=form"
            className="inline-flex shrink-0 items-center gap-2 border border-[#111111] px-5 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#111111] transition-colors hover:bg-[#111111] hover:text-[#F7F6F3]"
          >
            <span>View Form Underwear</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </section>
    </div>
  );
}
