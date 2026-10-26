import { Link } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { BRAND_NAME, BrandMark } from "../components/BrandLogo";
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
      <circle cx="340" cy="34" r="26" fill="#f2b13c" opacity="0.55" />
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

// A flat-vector "basket of harvest" scene — original, lightweight inline
// SVG (no external asset, no network request). Deliberately a wholesale
// market basket, not a plated meal: this is a mandi data platform, not a
// recipe site. Hidden below `lg` to keep the mobile hero focused on text.
function HarvestIllustration() {
  return (
    <svg viewBox="0 0 300 220" className="h-full w-full" aria-hidden="true">
      <circle cx="150" cy="108" r="92" fill="#fdfbf6" opacity="0.14" />
      <circle cx="150" cy="108" r="72" fill="#fdfbf6" opacity="0.92" />

      <path d="M70 72 Q60 50 82 44 Q80 68 70 72Z" fill="#4f8f42" />
      <path d="M225 80 Q238 58 258 65 Q245 86 225 80Z" fill="#4f8f42" />

      <circle cx="140" cy="88" r="17" fill="#99c78d" />
      <circle cx="113" cy="118" r="25" fill="#c3704a" />
      <circle cx="113" cy="109" r="4" fill="#3d7232" />
      <circle cx="167" cy="112" r="22" fill="#e0a52c" />
      <ellipse cx="197" cy="124" rx="15" ry="21" fill="#4f8f42" />

      <path d="M68 140 L232 140 L206 198 Q150 210 94 198 Z" fill="#a85735" />
      <path d="M68 140 L232 140 L226 153 L74 153 Z" fill="#8a452b" />
      {[83, 108, 133, 158, 183, 208].map((x) => (
        <line key={x} x1={x} y1="153" x2={x - 8} y2="197" stroke="#6b3620" strokeWidth="2" opacity="0.45" />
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

const EXPLORE_CARDS = [
  {
    n: "1",
    icon: "🗺️",
    to: "/agri/markets",
    title: "Explore markets",
    body: "Browse Karnataka's APMC markets by district.",
  },
  {
    n: "2",
    icon: "🔍",
    to: "/agri/commodities",
    title: "Explore commodities",
    body: "Search commodities and see where they're traded.",
  },
  {
    n: "3",
    icon: "⭐",
    to: "/agri/watchlist",
    title: "Your watchlist",
    body: "Track specific commodities or markets (login required).",
  },
];

export function AgriDashboardPage() {
  // Shared/cached across the dashboard, markets, and commodities pages —
  // see AgriDashboardSummaryContext. loading is only true before the very
  // first fetch anywhere in the app resolves; a background refresh on an
  // already-stale cache doesn't re-show the loading state.
  const { summary, loading, error } = useAgriDashboardSummary();

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <section className="relative overflow-hidden rounded-2xl bg-brand-forest px-6 py-10 text-white sm:py-14">
        <div className="absolute inset-0">
          <FieldsIllustration />
        </div>
        {/* Soft decorative blobs for depth — purely cosmetic, behind content. */}
        <div
          className="pointer-events-none absolute -right-14 -top-14 h-56 w-56 rounded-full bg-turmeric-400/15"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -bottom-16 left-1/4 h-48 w-48 rounded-full bg-terracotta-400/10"
          aria-hidden="true"
        />

        <div className="relative grid items-center gap-8 lg:grid-cols-[1.1fr_0.9fr]">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full bg-white/10 py-1 pl-1 pr-3 text-xs font-medium text-turmeric-100 ring-1 ring-inset ring-white/20">
              <span className="rounded-full bg-brand-cream p-0.5">
                <BrandMark className="h-5 w-5" />
              </span>
              Real, reported Karnataka mandi data
            </span>
            <h1 className="mt-4 text-2xl font-bold leading-tight sm:text-4xl">
              Explore crop prices. Compare markets.{" "}
              <span className="text-brand-gold">Track trends.</span>
            </h1>
            <p className="mt-3 max-w-xl text-leaf-50">
              {BRAND_NAME} brings together reported wholesale (mandi) prices for agricultural commodities across
              Karnataka's APMC markets — not retail or consumer prices, and not a live feed.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link
                to="/agri/markets"
                className="rounded-full bg-brand-terracotta px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-terracotta-dark"
              >
                Explore markets →
              </Link>
              <Link
                to="/agri/commodities"
                className="rounded-full bg-white/10 px-5 py-2.5 text-sm font-semibold text-white ring-1 ring-inset ring-white/25 transition hover:bg-white/20"
              >
                Browse commodities
              </Link>
            </div>
          </div>
          <div className="hidden h-48 lg:block">
            <HarvestIllustration />
          </div>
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

            <div className="mt-8 grid gap-4 sm:grid-cols-3">
              {EXPLORE_CARDS.map((card) => (
                <Link
                  key={card.to}
                  to={card.to}
                  className="group relative overflow-hidden rounded-xl border border-cream-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-leaf-300 hover:shadow-md"
                >
                  <span
                    className="pointer-events-none absolute -right-2 -top-5 select-none text-6xl font-black text-cream-100"
                    aria-hidden="true"
                  >
                    {card.n}
                  </span>
                  <span
                    className="relative inline-flex h-10 w-10 items-center justify-center rounded-full bg-leaf-100 text-lg"
                    aria-hidden="true"
                  >
                    {card.icon}
                  </span>
                  <h2 className="relative mt-3 font-semibold text-leaf-900">{card.title}</h2>
                  <p className="relative mt-1 text-sm text-leaf-900/60">{card.body}</p>
                </Link>
              ))}
            </div>
          </>
        )}
      </div>

      <AgriAttribution className="mt-8" />
    </div>
  );
}
