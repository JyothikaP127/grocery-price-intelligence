// Shown wherever prices are displayed, per the project's data policy: the
// dataset is synthetic/curated, never scraped, never presented as a live
// or verified retailer price. Deliberately understated — a fact label,
// not a warning banner.
export function DemoDataBanner({ className = "" }) {
  return (
    <p className={`text-xs text-gray-400 ${className}`}>
      Prices shown are curated demo data for this project — not live or verified retailer prices.
    </p>
  );
}
