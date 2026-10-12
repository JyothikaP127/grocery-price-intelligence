// A market's crawl_status (from agri_market_crawl_status) tells a viewer
// whether its data is known-complete. "partial" is real data, just not
// proven exhaustive for that market — must be disclosed, not hidden.
const LABELS = {
  completed: { text: "Complete", className: "bg-emerald-100 text-emerald-800" },
  partial: { text: "Partial — may be incomplete", className: "bg-amber-100 text-amber-800" },
  pending: { text: "Not yet crawled", className: "bg-gray-100 text-gray-600" },
  failed: { text: "Crawl failed", className: "bg-red-100 text-red-700" },
};

export function CrawlStatusBadge({ status }) {
  const info = LABELS[status] ?? LABELS.pending;
  return (
    <span className={`inline-flex shrink-0 items-center rounded-full px-2 py-0.5 text-xs font-medium ${info.className}`}>
      {info.text}
    </span>
  );
}
