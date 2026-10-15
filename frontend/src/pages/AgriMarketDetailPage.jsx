import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { AgriPriceTable } from "../components/AgriPriceTable";
import { AgriWatchButton } from "../components/AgriWatchButton";
import { CrawlStatusBadge } from "../components/CrawlStatusBadge";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { getLatestPrices, listMarkets } from "../services/agri";
import { toUserMessage } from "../utils/errorMessage";

const PAGE_SIZE = 25;

export function AgriMarketDetailPage() {
  const { id } = useParams();
  const marketId = Number(id);

  const [market, setMarket] = useState(null);
  const [result, setResult] = useState(null);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // The latest-prices response carries the nested market/commodity
  // objects, but a page with zero observations wouldn't — so the market's
  // own name/district/status comes from the markets list, not inferred
  // from row data that might not exist.
  useEffect(() => {
    let cancelled = false;
    listMarkets()
      .then((markets) => !cancelled && setMarket(markets.find((m) => m.id === marketId) ?? null))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [marketId]);

  // Navigating directly between two markets of the same page type (e.g.
  // editing the :id in the URL, or browser back/forward) reuses this
  // component instance rather than remounting it — without this, a
  // left-over offset from market A's page 2 would apply to market B's
  // fetch too, showing the wrong page (or an empty one) instead of
  // resetting to page 1.
  useEffect(() => {
    setOffset(0);
  }, [marketId]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getLatestPrices({ marketId, limit: PAGE_SIZE, offset })
      .then((data) => !cancelled && setResult(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [marketId, offset]);

  const hasNext = result ? offset + PAGE_SIZE < result.total : false;
  const hasPrev = offset > 0;

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <Link to="/agri/markets" className="text-sm text-leaf-900/50 hover:text-leaf-700">
        ← All markets
      </Link>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-leaf-900">{market?.name ?? "Market"}</h1>
          {market?.district && <p className="text-sm text-leaf-900/50">{market.district.name} district</p>}
        </div>
        <div className="flex items-center gap-3">
          {market && <CrawlStatusBadge status={market.crawl_status} />}
          <AgriWatchButton watchType="market" marketId={marketId} />
        </div>
      </div>

      {market?.crawl_status === "partial" && (
        <p className="mt-2 text-sm text-turmeric-600">
          This market's data is only partially crawled so far — some commodities reported here may be missing.
        </p>
      )}

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-6">
        {loading && <Spinner label="Loading prices..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load prices.")} />}
        {!loading && !error && result && result.observations.length === 0 && (
          <EmptyState title="No reported prices for this market yet." />
        )}
        {!loading && !error && result && result.observations.length > 0 && (
          <>
            <AgriPriceTable observations={result.observations} showMarket={false} showCommodity />
            <div className="mt-4 flex items-center justify-between text-sm text-leaf-900/60">
              <span>
                Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, result.total)} of {result.total}
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={!hasPrev}
                  onClick={() => setOffset((o) => Math.max(0, o - PAGE_SIZE))}
                  className="rounded-md border border-cream-300 px-3 py-1.5 font-medium text-leaf-900/70 disabled:opacity-40"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={!hasNext}
                  onClick={() => setOffset((o) => o + PAGE_SIZE)}
                  className="rounded-md border border-cream-300 px-3 py-1.5 font-medium text-leaf-900/70 disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </div>

      <p className="mt-6 text-sm">
        <Link to={`/agri/compare?market_id=${marketId}`} className="font-medium text-leaf-700 hover:underline">
          Compare commodities at this market →
        </Link>
      </p>

      <AgriAttribution className="mt-8" />
    </div>
  );
}
