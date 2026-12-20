"use client";

import React, { useState } from "react";

interface MediaFrameProps {
  imagePath: string | null | undefined;
  hoverImagePath?: string | null;
  alt: string;
  label?: string;
  sublabel?: string;
  aspectClass?: string;
  className?: string;
  priority?: boolean;
}

export function MediaFrame({
  imagePath,
  hoverImagePath,
  alt,
  label,
  sublabel,
  aspectClass = "aspect-[3/4]",
  className = "",
  priority = false,
}: MediaFrameProps) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const [hoverFailed, setHoverFailed] = useState<boolean>(false);

  const showPrimary = Boolean(imagePath && failedSrc !== imagePath);
  const showHover = Boolean(
    showPrimary && hoverImagePath && !hoverFailed && hoverImagePath !== imagePath
  );

  if (showPrimary && imagePath) {
    return (
      <div
        className={`relative overflow-hidden bg-[#EAE8E2] border border-[#252522]/10 ${aspectClass} ${className}`}
      >
        <img
          src={imagePath}
          alt={alt}
          loading={priority ? "eager" : "lazy"}
          onError={() => setFailedSrc(imagePath)}
          className={`h-full w-full object-cover object-[50%_20%] transition-all duration-700 ease-out ${
            showHover
              ? "group-hover:opacity-0 group-hover:scale-[1.02]"
              : "group-hover:scale-[1.025]"
          }`}
        />
        {showHover && hoverImagePath ? (
          <img
            src={hoverImagePath}
            alt=""
            aria-hidden="true"
            loading="lazy"
            onError={() => setHoverFailed(true)}
            className="absolute inset-0 h-full w-full object-cover object-[50%_20%] opacity-0 transition-all duration-700 ease-out group-hover:opacity-100 group-hover:scale-[1.02]"
          />
        ) : null}
      </div>
    );
  }

  return (
    <div
      role="img"
      aria-label={alt}
      className={`relative flex flex-col justify-between overflow-hidden bg-[#EAE8E2] border border-[#252522]/10 p-5 ${aspectClass} ${className}`}
    >
      <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.2em] text-[#888780]">
        <span>AUREN</span>
      </div>
      <div className="my-auto flex flex-col items-center justify-center py-6 text-center">
        <div className="h-16 w-[1px] bg-[#252522]/15 mb-4" />
        {label ? (
          <p className="text-xs font-medium uppercase tracking-[0.18em] text-[#252522]/80 max-w-[18ch]">
            {label}
          </p>
        ) : null}
        {sublabel ? (
          <p className="mt-1.5 text-[11px] text-[#888780] max-w-[24ch]">
            {sublabel}
          </p>
        ) : null}
      </div>
      <div className="h-4" />
    </div>
  );
}
