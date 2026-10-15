import { Link } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { Skeleton } from "../components/Skeleton";
import { ErrorMessage } from "../components/ErrorMessage";
import { useAgriDashboardSummary } from "../context/AgriDashboardSummaryContext";
import { toUserMessage } from "../utils/errorMessage";
import { formatDate } from "../utils/format";
import { describeCoverage, describeIngestionState } from "../utils/ingestionState";

// A simple, original crop-field motif — inline SVG, no external image, no
// network request. A sun, rolling leaf-green terraces, and a few wheat/crop
// strokes in turmeric. Purely decorative (aria-hidden), negligible cost.
function FieldsIllustration() {
  return (
    <svg viewBox="0 0 400 140" className="h-full w-full" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <circle cx="340" cy="34" r="26" fill="#f4d784" opacity="0.9" />
      <path d="M0 95 Q 100 60 200 90 T 400 85 V140 H0 Z" fill="#325c2a" opacity="0.55" />
      <path d="M0 115 Q 100 90 200 112 T 400 108 V140 H0 Z" fill="#3d7232" opacity="0.7" />
      <path d="M0 130 Q 100 112 200 128 T 400 126 V140 H0 Z" fill="#4f8f42" />
      {[40, 90, 140, 190, 240, 290, 340, 20, 365].map((x, i) => (
        <path
          key={x}
          d={`M${x} 140 V ${118 - (i % 3) * 6}`}
          stroke="#eec14f"
          strokeWidth="2.5"
          strokeLinecap="round"
          opacity="0.85"
        />
      ))}
    </svg>
  );
}

function StatCard({ label, value, accent = "leaf" }) {
  const accentClass =
    accent === "turmeric" ? "text-turmeric-600" : accent === "terracotta" ? "text-terracotta-500" : "text-leaf-700";
  return (
    <div className="rounded-xl border border-cream-200 bg-white p-4 shadow-sm">
      <p className="text-xs font-semibold uppercase tracking-wide text-leaf-900/50">{label}</p>
      <p className={`mt-1 text-2xl font-bold ${accentClass}`}>{value}</p>
    </div>
  );
}

function StatCardSkeleton() {
  return (
    <div className="rounded-xl border border-cream-200 bg-white p-4 shadow-sm">
      <Skeleton className="h-3 w-20" />
      <Skeleton className="mt-2 h-7 w-12" />
    </div>
  );
}

export function AgriDashboardPage() {
  // Shared/cached across the dashboard, markets, and commodities pages —
  // see AgriDashboardSummaryContext. loading is only true before the very
  // first fetch anywhere in the app resolves; a background refresh on an
  // already-stale cache doesn't re-show the loading state.
  const { summary, loading, error } = useAgriDashboardSummary();

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <section className="relative overflow-hidden rounded-2xl bg-leaf-800 px-6 py-10 text-white sm:py-12">
        <div className="absolute inset-0">
          <FieldsIllustration />
        </div>
        <div className="relative max-w-2xl">
          <h1 className="text-2xl font-bold sm:text-3xl">Karnataka Agricultural Market Intelligence</h1>
          <p className="mt-2 text-leaf-50">
            Reported wholesale (mandi) prices for agricultural commodities across Karnataka's APMC markets — not
            retail or consumer prices, and not a live feed.
          </p>
        </div>
      </section>

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-6">
        {loading && (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
            {Array.from({ length: 5 }).map((_, i) => (
              <StatCardSkeleton key={i} />
            ))}
          </div>
        )}
        {/* A failed background refresh (the cache was stale and a silent
            refetch failed) must not blank out a still-valid cached summary —
            only show the error when there's nothing cached to fall back on. */}
        {!loading && !summary && error && (
          <ErrorMessage message={toUserMessage(error, "Unable to load the dashboard.")} />
        )}
        {!loading && summary && (
          <>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
              <StatCard label="Observations" value={summary.total_observations.toLocaleString()} />
              <StatCard label="Districts covered" value={summary.districts_covered} />
              <StatCard label="Markets with data" value={summary.markets_with_data} />
              <StatCard label="Commodities tracked" value={summary.commodities_tracked} accent="turmeric" />
              <StatCard label="Flagged observations" value={summary.anomalous_observations} accent="terracotta" />
            </div>

            <div className="mt-6 rounded-xl border border-cream-200 bg-white p-4 shadow-sm">
              <p className="text-sm font-medium text-leaf-900">Crawl coverage</p>
              {(() => {
                const stateNotice = describeIngestionState(summary);
                if (stateNotice) {
                  return (
                    <p
                      className={`mt-1 text-sm ${
                        stateNotice.tone === "warning" ? "text-terracotta-500" : "text-leaf-900/60"
                      }`}
                    >
                      <span className="font-medium">{stateNotice.title}</span> {stateNotice.description}
                    </p>
                  );
                }
                const coverage = describeCoverage(summary);
                return (
                  <>
                    <p className="mt-1 text-sm text-leaf-900/70">
                      {summary.markets_completed} of {summary.known_markets_total} known Karnataka markets fully
                      crawled.{" "}
                      <span
                        className={`font-medium ${
                          coverage.tone === "success" ? "text-leaf-700" : "text-turmeric-600"
                        }`}
                      >
                        {coverage.text}
                      </span>
                    </p>
                    <p className="mt-1 text-sm text-leaf-900/50">
                      Observations span {formatDate(summary.earliest_observation_date)} to{" "}
                      {formatDate(summary.latest_observation_date)}.
                    </p>
                  </>
                );
              })()}
            </div>

            <div className="mt-6 grid gap-4 sm:grid-cols-3">
              <Link
                to="/agri/markets"
                className="rounded-xl border border-cream-200 bg-white p-5 shadow-sm transition hover:border-leaf-300 hover:shadow-md"
              >
                <h2 className="font-semibold text-leaf-900">Explore markets</h2>
                <p className="mt-1 text-sm text-leaf-900/60">Browse Karnataka's APMC markets by district.</p>
              </Link>
              <Link
                to="/agri/commodities"
                className="rounded-xl border border-cream-200 bg-white p-5 shadow-sm transition hover:border-leaf-300 hover:shadow-md"
              >
                <h2 className="font-semibold text-leaf-900">Explore commodities</h2>
                <p className="mt-1 text-sm text-leaf-900/60">Search commodities and see where they're traded.</p>
              </Link>
              <Link
                to="/agri/watchlist"
                className="rounded-xl border border-cream-200 bg-white p-5 shadow-sm transition hover:border-leaf-300 hover:shadow-md"
              >
                <h2 className="font-semibold text-leaf-900">Your watchlist</h2>
                <p className="mt-1 text-sm text-leaf-900/60">Track specific commodities or markets (login required).</p>
              </Link>
            </div>
          </>
        )}
      </div>

      <AgriAttribution className="mt-8" />
    </div>
  );
}
