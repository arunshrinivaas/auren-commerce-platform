import Link from "next/link";
import { ArrowRight } from "lucide-react";

import { MediaFrame } from "@/components/shared/MediaFrame";
import { formatINR } from "@/lib/format";
import { fetchFormProducts } from "@/lib/server-api";

export const dynamic = "force-dynamic";

const BESPOKE_STAGES = [
  {
    step: "01",
    title: "Private Consultation",
    body: "Submit your commission brief and consultation preferences. An AUREN master patternmaker reviews proportion, drape, and fabric direction with you.",
  },
  {
    step: "02",
    title: "Encrypted Measurements",
    body: "Your centimetre measurements are captured under explicit consent and encrypted at rest using AES-256-GCM before pattern drafting begins.",
  },
  {
    step: "03",
    title: "Pattern Revisions & Approval",
    body: "Review each numbered pattern revision in your account. Request adjustments or grant explicit approval on the active revision before checkout.",
  },
  {
    step: "04",
    title: "Handcrafted Production",
    body: "Upon checkout, your approved specification and isolated production snapshot are locked for atelier crafting and tracked through dispatch.",
  },
];

export default async function AtelierBespokePage() {
  let bespokeProducts: Awaited<ReturnType<typeof fetchFormProducts>> = [];
  let apiError = false;

  try {
    const allForm = await fetchFormProducts();
    bespokeProducts = allForm.filter(
      (p) => p.fulfillment_mode === "ATELIER_BESPOKE"
    );
  } catch {
    apiError = true;
  }

  return (
    <div className="bg-[#F5F3EE] text-[#111111]">
      {/* Hero */}
      <section className="auren-container auren-section border-b border-[#EAE8E2]">
        <div className="grid grid-cols-1 items-center gap-[clamp(2rem,4vw,5rem)] lg:grid-cols-12">
          <div className="lg:col-span-6 space-y-6">
            <p className="text-[11px] uppercase tracking-[0.22em] text-[#888780]">
              AUREN Atelier · Bespoke Commissions
            </p>
            <h1 className="auren-h1 font-medium text-[#111111]">
              Individually Patterned,{" "}
              <span className="block">Explicitly Approved.</span>
            </h1>
            <p className="max-w-xl text-sm leading-relaxed text-[#252522]">
              Unlike Customised Essentials—which tailors an existing AUREN base block—Atelier
              Bespoke develops a dedicated pattern from scratch through private consultation,
              iterative revision review, and explicit client sign-off prior to checkout.
            </p>

            <div className="flex flex-wrap gap-3 pt-2">
              <a
                href="#bespoke-catalogue"
                className="inline-flex items-center gap-2 border border-[#111111] bg-[#111111] px-6 py-3.5 text-xs font-medium uppercase tracking-[0.18em] text-[#F5F3EE] hover:bg-[#252522]"
              >
                <span>View Bespoke Services</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </a>
              <Link
                href="/form"
                className="inline-flex items-center border border-[#252522]/35 px-6 py-3.5 text-xs font-medium uppercase tracking-[0.18em] text-[#111111] hover:border-[#111111]"
              >
                Compare Customised Essentials
              </Link>
              <Link
                href="/account/commissions"
                className="inline-flex items-center border border-[#252522]/35 px-6 py-3.5 text-xs font-medium uppercase tracking-[0.18em] text-[#111111] hover:border-[#111111]"
              >
                My Commissions
              </Link>
            </div>
          </div>

          <div className="lg:col-span-6">
            <MediaFrame
              imagePath="/images/editorial/atelier-study.jpg"
              alt="AUREN Atelier Bespoke pattern study"
              label="Atelier Bespoke"
              sublabel="Consultation · Revision · Craft"
              aspectClass="aspect-[4/3]"
              priority
            />
          </div>
        </div>
      </section>

      {/* Process */}
      <section className="auren-container auren-section border-b border-[#EAE8E2]">
        <div className="mb-10">
          <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
            Commission Lifecycle
          </p>
          <h2 className="mt-2 auren-h2 font-medium text-[#111111]">
            From Consultation to Handcrafted Garment
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {BESPOKE_STAGES.map((stage) => (
            <div
              key={stage.step}
              className="border border-[#EAE8E2] bg-[#F7F6F3] p-6 space-y-3"
            >
              <p className="text-[11px] uppercase tracking-[0.2em] text-[#888780]">
                {stage.step}
              </p>
              <h3 className="text-base font-medium text-[#111111]">{stage.title}</h3>
              <p className="text-xs leading-relaxed text-[#252522]">{stage.body}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Live Bespoke Catalogue */}
      <section id="bespoke-catalogue" className="auren-container auren-section">
        <div className="flex flex-wrap items-end justify-between gap-4 border-b border-[#EAE8E2] pb-4">
          <div>
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              Eligible Services
            </p>
            <h2 className="mt-1.5 auren-h2 font-medium text-[#111111]">
              Atelier Bespoke Commissions
            </h2>
          </div>
          <Link
            href="/account/commissions"
            className="text-xs font-medium uppercase tracking-[0.14em] text-[#252522] underline hover:text-[#111111]"
          >
            Track Active Commissions
          </Link>
        </div>

        {apiError ? (
          <div className="mt-8 border border-[#EAE8E2] bg-[#EAE8E2]/40 p-6 text-xs text-[#252522]">
            Live bespoke service data is currently unavailable. Please try again shortly.
          </div>
        ) : bespokeProducts.length === 0 ? (
          <div className="mt-8 border border-[#EAE8E2] bg-[#EAE8E2]/25 p-10 text-center">
            <p className="text-sm font-medium text-[#111111]">
              Atelier Bespoke seasonal commissions are currently in curation review.
            </p>
            <p className="mx-auto mt-2 max-w-md text-xs leading-relaxed text-[#888780]">
              Approved Atelier Bespoke services appear here once released by our atelier
              curators. Existing commission holders can manage their active commissions in
              their account.
            </p>
            <div className="mt-6 flex flex-wrap justify-center gap-4">
              <Link
                href="/account/commissions"
                className="border border-[#111111] bg-[#111111] px-6 py-3 text-xs font-medium uppercase tracking-[0.16em] text-[#F5F3EE] hover:bg-[#252522]"
              >
                My Commissions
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
          <div className="mt-8 grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-3">
            {bespokeProducts.map((item) => (
              <Link
                key={item.id}
                href={`/form/${item.slug}`}
                className="group block border border-[#EAE8E2] bg-[#F7F6F3] p-5 transition-colors hover:border-[#252522]/50"
              >
                <MediaFrame
                  imagePath={item.primary_image_path}
                  alt={item.name}
                  label="Atelier Bespoke"
                  sublabel={item.name}
                  aspectClass="aspect-[3/4]"
                />
                <div className="mt-4 flex items-start justify-between gap-3">
                  <div>
                    <p className="text-[10px] uppercase tracking-[0.16em] text-[#888780]">
                      Requires {item.required_membership_tier}
                    </p>
                    <h3 className="mt-1 text-base font-medium text-[#111111] group-hover:underline">
                      {item.name}
                    </h3>
                  </div>
                  <p className="text-sm font-medium text-[#111111]">
                    From {formatINR(item.price_paise)}
                  </p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
