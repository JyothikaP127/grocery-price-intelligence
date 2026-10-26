// CropValue brand: the emblem cropped from the supplied logo (public/logo.png →
// public/brand/cropvalue-mark.webp, see scripts/generate-brand-assets.mjs) plus a
// live-text wordmark in the logo's colours (forest "Crop", terracotta "Value").

export const BRAND_NAME = "CropValue";
export const BRAND_TAGLINE = "Explore crop prices. Compare markets. Track trends.";

/** The round sprout-and-fields emblem. Decorative by default (next to the wordmark). */
export function BrandMark({ className = "h-9 w-9", alt = "" }) {
  return (
    <img
      src="/brand/cropvalue-mark.webp"
      width="128"
      height="128"
      alt={alt}
      decoding="async"
      className={`shrink-0 select-none ${className}`}
    />
  );
}

/** "CropValue" in the logo's two colours. */
export function BrandWordmark({ className = "text-xl" }) {
  return (
    <span className={`font-extrabold tracking-tight ${className}`}>
      <span className="text-brand-forest">Crop</span>
      <span className="text-brand-terracotta">Value</span>
    </span>
  );
}

/** Emblem + wordmark, as used in the navbar, footer and account pages. */
export function BrandLogo({ markClassName, wordmarkClassName, className = "" }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <BrandMark className={markClassName} />
      <BrandWordmark className={wordmarkClassName} />
    </span>
  );
}
