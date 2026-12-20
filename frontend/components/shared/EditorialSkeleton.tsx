import React from "react";

interface EditorialSkeletonProps {
  variant?: "list" | "grid" | "split" | "table";
  label?: string;
}

export function EditorialSkeleton({
  variant = "list",
  label = "Loading",
}: EditorialSkeletonProps) {
  if (variant === "grid") {
    return (
      <div
        role="status"
        aria-label={label}
        className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4"
      >
        {[0, 1, 2, 3].map((idx) => (
          <div key={idx} className="space-y-3">
            <div className="aspect-[3/4] w-full animate-pulse bg-[#EAE8E2]" />
            <div className="h-3.5 w-2/3 animate-pulse bg-[#EAE8E2]" />
            <div className="h-3 w-1/3 animate-pulse bg-[#EAE8E2]" />
          </div>
        ))}
      </div>
    );
  }

  if (variant === "split") {
    return (
      <div
        role="status"
        aria-label={label}
        className="mt-10 grid grid-cols-1 gap-12 lg:grid-cols-12"
      >
        <div className="space-y-6 lg:col-span-7">
          <div className="h-20 w-full animate-pulse bg-[#EAE8E2]" />
          <div className="h-12 w-full animate-pulse bg-[#EAE8E2]" />
          <div className="h-12 w-full animate-pulse bg-[#EAE8E2]" />
        </div>
        <div className="lg:col-span-5">
          <div className="h-56 w-full animate-pulse bg-[#EAE8E2]" />
        </div>
      </div>
    );
  }

  if (variant === "table") {
    return (
      <div role="status" aria-label={label} className="mt-8 space-y-4">
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[0, 1, 2, 3].map((idx) => (
            <div key={idx} className="aspect-[3/4] w-full animate-pulse bg-[#EAE8E2]" />
          ))}
        </div>
        <div className="h-10 w-full animate-pulse bg-[#EAE8E2]" />
        <div className="h-10 w-full animate-pulse bg-[#EAE8E2]" />
      </div>
    );
  }

  return (
    <div role="status" aria-label={label} className="mt-8 space-y-4">
      {[0, 1, 2].map((idx) => (
        <div
          key={idx}
          className="flex items-center gap-5 border border-[#EAE8E2] p-4"
        >
          <div className="h-20 w-16 shrink-0 animate-pulse bg-[#EAE8E2]" />
          <div className="flex-1 space-y-2.5">
            <div className="h-3.5 w-1/2 animate-pulse bg-[#EAE8E2]" />
            <div className="h-3 w-1/3 animate-pulse bg-[#EAE8E2]" />
          </div>
          <div className="h-4 w-20 animate-pulse bg-[#EAE8E2]" />
        </div>
      ))}
    </div>
  );
}
