import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { getDashboardSummary } from "../services/agri";
import { toUserMessage } from "../utils/errorMessage";
import { formatDate } from "../utils/format";
import { describeCoverage, describeIngestionState } from "../utils/ingestionState";

function StatCard({ label, value }) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">{label}</p>
      <p className="mt-1 text-2xl font-bold text-gray-900">{value}</p>
    </div>
  );
}

export function AgriDashboardPage() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getDashboardSummary()
      .then((data) => !cancelled && setSummary(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <section className="rounded-xl bg-emerald-800 px-6 py-10 text-white">
        <h1 className="text-2xl font-bold sm:text-3xl">Karnataka Agricultural Market Intelligence</h1>
        <p className="mt-2 max-w-2xl text-emerald-50">
          Reported wholesale (mandi) prices for agricultural commodities across Karnataka's APMC markets — not
          retail or consumer prices, and not a live feed.
        </p>
      </section>

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-6">
        {loading && <Spinner label="Loading dashboard..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load the dashboard.")} />}
        {!loading && !error && summary && (
          <>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
              <StatCard label="Observations" value={summary.total_observations.toLocaleString()} />
              <StatCard label="Districts covered" value={summary.districts_covered} />
              <StatCard label="Markets with data" value={summary.markets_with_data} />
              <StatCard label="Commodities tracked" value={summary.commodities_tracked} />
              <StatCard label="Flagged observations" value={summary.anomalous_observations} />
            </div>

            <div className="mt-6 rounded-xl border border-gray-200 bg-white p-4">
              <p className="text-sm font-medium text-gray-900">Crawl coverage</p>
              {(() => {
                const stateNotice = describeIngestionState(summary);
                if (stateNotice) {
                  return (
                    <p
                      className={`mt-1 text-sm ${
                        stateNotice.tone === "warning" ? "text-amber-700" : "text-gray-600"
                      }`}
                    >
                      <span className="font-medium">{stateNotice.title}</span> {stateNotice.description}
                    </p>
                  );
                }
                const coverage = describeCoverage(summary);
                return (
                  <>
                    <p className="mt-1 text-sm text-gray-600">
                      {summary.markets_completed} of {summary.known_markets_total} known Karnataka markets fully
                      crawled.{" "}
                      <span
                        className={`font-medium ${
                          coverage.tone === "success" ? "text-emerald-700" : "text-amber-700"
                        }`}
                      >
                        {coverage.text}
                      </span>
                    </p>
                    <p className="mt-1 text-sm text-gray-500">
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
                className="rounded-xl border border-gray-200 bg-white p-5 hover:border-emerald-300"
              >
                <h2 className="font-semibold text-gray-900">Explore markets</h2>
                <p className="mt-1 text-sm text-gray-500">Browse Karnataka's APMC markets by district.</p>
              </Link>
              <Link
                to="/agri/commodities"
                className="rounded-xl border border-gray-200 bg-white p-5 hover:border-emerald-300"
              >
                <h2 className="font-semibold text-gray-900">Explore commodities</h2>
                <p className="mt-1 text-sm text-gray-500">Search commodities and see where they're traded.</p>
              </Link>
              <Link
                to="/agri/watchlist"
                className="rounded-xl border border-gray-200 bg-white p-5 hover:border-emerald-300"
              >
                <h2 className="font-semibold text-gray-900">Your watchlist</h2>
                <p className="mt-1 text-sm text-gray-500">Track specific commodities or markets (login required).</p>
              </Link>
            </div>
          </>
        )}
      </div>

      <AgriAttribution className="mt-8" />
    </div>
  );
}
