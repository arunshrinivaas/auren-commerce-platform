import Link from "next/link";
import { notFound } from "next/navigation";
import React from "react";

import { BespokeCommissionRequestForm } from "@/components/bespoke/BespokeCommissionRequestForm";
import { CustomisedEssentialsConfigurator } from "@/components/form/CustomisedEssentialsConfigurator";
import { MediaFrame } from "@/components/shared/MediaFrame";
import { formatINR } from "@/lib/format";
import {
  BackendApiError,
  fetchFormProductOptions,
  fetchProductBySlug,
} from "@/lib/server-api";

export const dynamic = "force-dynamic";

interface FormProductPageProps {
  params: Promise<{ slug: string }>;
}

export default async function FormProductPage({ params }: FormProductPageProps) {
  const { slug } = await params;

  let product;
  let options;
  try {
    [product, options] = await Promise.all([
      fetchProductBySlug(slug),
      fetchFormProductOptions(slug),
    ]);
  } catch (err) {
    if (err instanceof BackendApiError && err.status === 404) {
      notFound();
    }
    throw err;
  }

  const isBespoke = options.fulfillment_mode === "ATELIER_BESPOKE";

  return (
    <div className="auren-container auren-page-py">
      <nav
        aria-label="Breadcrumb"
        className="mb-6 sm:mb-8 text-[11px] uppercase tracking-[0.16em] text-[#888780]"
      >
        <Link href="/form" className="hover:text-[#111111]">
          AUREN Form
        </Link>
        <span className="mx-2">/</span>
        <span className="text-[#111111]">{product.name}</span>
      </nav>

      {isBespoke ? (
        <div className="grid grid-cols-1 gap-[clamp(1.75rem,3.5vw,4rem)] lg:grid-cols-12">
          <div className="lg:col-span-6">
            <MediaFrame
              imagePath={product.primary_image?.image_path}
              alt={product.name}
              label="Atelier Bespoke"
              sublabel={product.name}
              aspectClass="aspect-[3/4]"
              priority
            />
          </div>

          <div className="lg:col-span-6 space-y-6">
            <div className="border-b border-[#EAE8E2] pb-6">
              <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
                Atelier Bespoke
              </p>
              <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
                {product.name}
              </h1>
              <p className="mt-1.5 text-sm text-[#888780]">{product.subtitle}</p>
              <p className="mt-4 text-xl font-medium text-[#111111]">
                From {formatINR(options.base_price_paise)}
              </p>
            </div>

            <p className="text-sm leading-relaxed text-[#252522]">
              {product.description}
            </p>

            <BespokeCommissionRequestForm product={product} />
          </div>
        </div>
      ) : (
        <div className="space-y-8">
          <div className="border-b border-[#EAE8E2] pb-6">
            <p className="text-[11px] uppercase tracking-[0.18em] text-[#888780]">
              Customised Essentials
            </p>
            <h1 className="mt-2 auren-h1 font-medium text-[#111111]">
              {product.name}
            </h1>
            <p className="mt-1.5 max-w-2xl text-sm text-[#888780]">{product.subtitle}</p>
          </div>

          <CustomisedEssentialsConfigurator product={product} options={options} />
        </div>
      )}
    </div>
  );
}
