import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { AgriPriceHistoryChart } from "../components/AgriPriceHistoryChart";
import { CommodityEmoji } from "../components/CommodityEmoji";
import { TrendIndicator } from "../components/TrendIndicator";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { getPriceHistory } from "../services/agri";
import { downloadCsv, historyToCsv, slugify } from "../utils/csv";
import { toUserMessage } from "../utils/errorMessage";
import { computeTrend } from "../utils/trend";

export function AgriPriceHistoryPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const commodityId = searchParams.get("commodity_id") ? Number(searchParams.get("commodity_id")) : null;
  const marketId = searchParams.get("market_id") ? Number(searchParams.get("market_id")) : null;
  const fromDate = searchParams.get("from_date") ?? "";
  const toDate = searchParams.get("to_date") ?? "";

  const [history, setHistory] = useState(null);
  const [loading, setLoading] = useState(Boolean(commodityId));
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!commodityId) {
      setHistory(null);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    getPriceHistory({ commodityId, marketId, fromDate: fromDate || undefined, toDate: toDate || undefined })
      .then((data) => !cancelled && setHistory(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [commodityId, marketId, fromDate, toDate]);

  function updateParam(key, value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    setSearchParams(next);
  }

  if (!commodityId) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <h1 className="text-xl font-semibold text-leaf-900">Price history</h1>
        <p className="mt-2 text-sm text-leaf-900/50">Open this from a commodity page to see its reported history.</p>
        <Link to="/agri/commodities" className="mt-4 inline-block font-medium text-leaf-700 hover:underline">
          ← Browse commodities
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="text-xl font-semibold text-leaf-900">
        {history?.commodity && <CommodityEmoji name={history.commodity.name} className="text-2xl" />}
        {history?.commodity?.name ?? "Commodity"} — price history
        {history?.market && ` at ${history.market.name}`}
      </h1>
      <p className="mt-1 text-sm text-leaf-900/50">Historical reported observations only — no predictions.</p>

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-4 flex flex-wrap items-end gap-3 rounded-xl border border-cream-200 bg-white p-4">
        <label className="text-sm">
          <span className="block text-xs font-medium text-leaf-900/50">From</span>
          <input
            type="date"
            value={fromDate}
            onChange={(e) => updateParam("from_date", e.target.value)}
            className="mt-1 rounded-md border border-cream-300 px-2 py-1.5 text-sm"
          />
        </label>
        <label className="text-sm">
          <span className="block text-xs font-medium text-leaf-900/50">To</span>
          <input
            type="date"
            value={toDate}
            onChange={(e) => updateParam("to_date", e.target.value)}
            className="mt-1 rounded-md border border-cream-300 px-2 py-1.5 text-sm"
          />
        </label>
        {marketId && (
          <button
            type="button"
            onClick={() => updateParam("market_id", "")}
            className="rounded-md border border-cream-300 px-3 py-1.5 text-sm font-medium text-leaf-900/70 hover:bg-cream-100"
          >
            Show state average instead
          </button>
        )}
      </div>

      <div className="mt-4 rounded-xl border border-cream-200 bg-white p-4">
        {loading && <Spinner label="Loading price history..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load price history.")} />}
        {!loading && !error && history && <AgriPriceHistoryChart series={history.series} mode={history.mode} />}
      </div>

      {!loading && !error && history && history.series.length > 0 && (
        <div className="mt-4">
          <TrendIndicator trend={computeTrend(history.series)} />
        </div>
      )}

      {!loading && !error && history && history.series.length > 0 && (
        <div className="mt-4">
          <button
            type="button"
            onClick={() => {
              const name = slugify(history.commodity?.name) + (history.market ? `-${slugify(history.market.name)}` : "-state-average");
              downloadCsv(`mandi-price-history-${name}-${new Date().toISOString().slice(0, 10)}.csv`, historyToCsv(history.series));
            }}
            className="rounded-md border border-cream-300 px-3 py-1.5 text-sm font-medium text-leaf-900/70 hover:bg-cream-100"
          >
            ⬇ Export this chart's data as CSV
          </button>
        </div>
      )}

      <AgriAttribution className="mt-6" />
    </div>
  );
}
