import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { AgriPriceTable } from "../components/AgriPriceTable";
import { AgriWatchButton } from "../components/AgriWatchButton";
import { CrawlStatusBadge } from "../components/CrawlStatusBadge";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { fetchAllLatestPrices, getLatestPrices, listCommodities, listMarkets } from "../services/agri";
import { getCommodityEmoji } from "../utils/commodityVisual";
import { downloadCsv, observationsToCsv, slugify } from "../utils/csv";
import { toUserMessage } from "../utils/errorMessage";

const PAGE_SIZE = 25;

export function AgriMarketDetailPage() {
  const { id } = useParams();
  const marketId = Number(id);
  const [searchParams, setSearchParams] = useSearchParams();
  const commodityId = searchParams.get("commodity_id") ? Number(searchParams.get("commodity_id")) : null;

  const [market, setMarket] = useState(null);
  const [commodities, setCommodities] = useState([]);
  const [result, setResult] = useState(null);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [exportNotice, setExportNotice] = useState(null);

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

  // Populates the commodity filter dropdown — the full catalog, not scoped
  // to this market, since there's no "commodities at market X" endpoint;
  // picking one this market never reported simply shows a real empty state,
  // which is honest (not an error), not a reason to avoid offering it.
  useEffect(() => {
    let cancelled = false;
    listCommodities()
      .then((data) => !cancelled && setCommodities(data))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  // Navigating directly between two markets of the same page type (e.g.
  // editing the :id in the URL, or browser back/forward) reuses this
  // component instance rather than remounting it — without this, a
  // left-over offset from market A's page 2 would apply to market B's
  // fetch too, showing the wrong page (or an empty one) instead of
  // resetting to page 1. Also resets when the commodity filter changes,
  // for the same reason.
  useEffect(() => {
    setOffset(0);
  }, [marketId, commodityId]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getLatestPrices({ marketId, commodityId, limit: PAGE_SIZE, offset })
      .then((data) => !cancelled && setResult(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [marketId, commodityId, offset]);

  function handleCommodityChange(value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set("commodity_id", value);
    else next.delete("commodity_id");
    setSearchParams(next);
  }

  async function handleExport() {
    setExporting(true);
    setExportNotice(null);
    try {
      const { rows, truncated } = await fetchAllLatestPrices({ marketId, commodityId });
      const name = slugify(market?.name) + (commodityId ? `-${slugify(commodities.find((c) => c.id === commodityId)?.name)}` : "");
      downloadCsv(`mandi-prices-${name}-${new Date().toISOString().slice(0, 10)}.csv`, observationsToCsv(rows));
      if (truncated) {
        setExportNotice(`Export capped at ${rows.length} rows — more observations matched this filter than the export limit.`);
      }
    } catch {
      setExportNotice("Could not export CSV — try again.");
    } finally {
      setExporting(false);
    }
  }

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

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <label className="text-sm">
          <span className="sr-only">Filter by commodity</span>
          <select
            value={commodityId ?? ""}
            onChange={(e) => handleCommodityChange(e.target.value)}
            className="rounded-md border border-cream-300 bg-white px-3 py-2 text-sm text-leaf-900/70 focus:border-leaf-500 focus:outline-none"
          >
            <option value="">Filter by commodity: all</option>
            {commodities.map((c) => (
              <option key={c.id} value={c.id}>
                {getCommodityEmoji(c.name)} {c.name}
              </option>
            ))}
          </select>
        </label>
        {result && result.observations.length > 0 && (
          <button
            type="button"
            onClick={handleExport}
            disabled={exporting}
            className="rounded-md border border-cream-300 px-3 py-1.5 text-sm font-medium text-leaf-900/70 hover:bg-cream-100 disabled:opacity-50"
          >
            {exporting ? "Preparing CSV..." : "⬇ Export CSV"}
          </button>
        )}
        {exportNotice && <p className="text-xs text-turmeric-600">{exportNotice}</p>}
      </div>

      <div className="mt-6">
        {loading && <Spinner label="Loading prices..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load prices.")} />}
        {!loading && !error && result && result.observations.length === 0 && (
          <EmptyState
            title={commodityId ? "No reported prices for this commodity at this market." : "No reported prices for this market yet."}
          />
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
