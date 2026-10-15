// A market's crawl_status (from agri_market_crawl_status) tells a viewer
// whether its data is known-complete. "partial" is real data, just not
// proven exhaustive for that market — must be disclosed, not hidden.
const LABELS = {
  completed: { text: "Complete", className: "bg-leaf-100 text-leaf-800" },
  partial: { text: "Partial — may be incomplete", className: "bg-turmeric-100 text-turmeric-700" },
  pending: { text: "Not yet crawled", className: "bg-cream-200 text-leaf-900/60" },
  failed: { text: "Crawl failed", className: "bg-terracotta-100 text-terracotta-600" },
};

export function CrawlStatusBadge({ status }) {
  const info = LABELS[status] ?? LABELS.pending;
  return (
    <span className={`inline-flex shrink-0 items-center rounded-full px-2 py-0.5 text-xs font-medium ${info.className}`}>
      {info.text}
    </span>
  );
}
