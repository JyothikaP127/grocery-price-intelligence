import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { AgriPriceTable } from "../components/AgriPriceTable";
import { AgriWatchButton } from "../components/AgriWatchButton";
import { CommodityEmoji } from "../components/CommodityEmoji";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { useAgriDistricts } from "../hooks/useAgriDistricts";
import { fetchAllLatestPrices, getLatestPrices, listCommodities, listMarkets } from "../services/agri";
import { downloadCsv, observationsToCsv, slugify } from "../utils/csv";
import { toUserMessage } from "../utils/errorMessage";

const PAGE_SIZE = 25;

export function AgriCommodityDetailPage() {
  const { id } = useParams();
  const commodityId = Number(id);
  const [searchParams, setSearchParams] = useSearchParams();
  const districtId = searchParams.get("district_id") ? Number(searchParams.get("district_id")) : null;
  const marketId = searchParams.get("market_id") ? Number(searchParams.get("market_id")) : null;

  const [commodity, setCommodity] = useState(null);
  const [result, setResult] = useState(null);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [exportNotice, setExportNotice] = useState(null);

  const { districts } = useAgriDistricts();
  // Markets scoped to the chosen district (or every market if none chosen
  // yet) — lets the filter drill down commodity -> district -> market using
  // only the existing /agri/markets?district_id= endpoint.
  const [marketsForDistrict, setMarketsForDistrict] = useState([]);

  useEffect(() => {
    let cancelled = false;
    listCommodities()
      .then((list) => !cancelled && setCommodity(list.find((c) => c.id === commodityId) ?? null))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [commodityId]);

  useEffect(() => {
    let cancelled = false;
    listMarkets({ districtId })
      .then((data) => !cancelled && setMarketsForDistrict(data))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [districtId]);

  // Same reasoning as AgriMarketDetailPage: a direct id change (URL edit,
  // back/forward) reuses this component instance, so a stale offset from
  // a previous commodity's page 2+ must not leak into the new one. Also
  // resets whenever either filter changes.
  useEffect(() => {
    setOffset(0);
  }, [commodityId, districtId, marketId]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getLatestPrices({ commodityId, districtId, marketId, limit: PAGE_SIZE, offset })
      .then((data) => !cancelled && setResult(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [commodityId, districtId, marketId, offset]);

  function handleDistrictChange(value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set("district_id", value);
    else next.delete("district_id");
    next.delete("market_id"); // a market in the old district may not exist in the new one
    setSearchParams(next);
  }

  function handleMarketChange(value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set("market_id", value);
    else next.delete("market_id");
    setSearchParams(next);
  }

  async function handleExport() {
    setExporting(true);
    setExportNotice(null);
    try {
      const { rows, truncated } = await fetchAllLatestPrices({ commodityId, districtId, marketId });
      const marketSuffix = marketId ? `-${slugify(marketsForDistrict.find((m) => m.id === marketId)?.name)}` : "";
      const districtSuffix = !marketId && districtId ? `-${slugify(districts.find((d) => d.id === districtId)?.name)}` : "";
      downloadCsv(
        `mandi-prices-${slugify(commodity?.name)}${districtSuffix}${marketSuffix}-${new Date().toISOString().slice(0, 10)}.csv`,
        observationsToCsv(rows),
      );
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
      <Link to="/agri/commodities" className="text-sm text-leaf-900/50 hover:text-leaf-700">
        ← All commodities
      </Link>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-leaf-900">
            {commodity && <CommodityEmoji name={commodity.name} className="text-2xl" />}
            {commodity?.name ?? "Commodity"}
          </h1>
          {commodity && (
            <p className="text-sm text-leaf-900/50">
              {commodity.market_count} market{commodity.market_count === 1 ? "" : "s"} reporting
            </p>
          )}
        </div>
        <AgriWatchButton watchType="commodity" commodityId={commodityId} />
      </div>

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <label className="text-sm">
          <span className="sr-only">Filter by district</span>
          <select
            value={districtId ?? ""}
            onChange={(e) => handleDistrictChange(e.target.value)}
            className="rounded-md border border-cream-300 bg-white px-3 py-2 text-sm text-leaf-900/70 focus:border-leaf-500 focus:outline-none"
          >
            <option value="">Filter by district: all</option>
            {districts.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm">
          <span className="sr-only">Filter by market</span>
          <select
            value={marketId ?? ""}
            onChange={(e) => handleMarketChange(e.target.value)}
            className="rounded-md border border-cream-300 bg-white px-3 py-2 text-sm text-leaf-900/70 focus:border-leaf-500 focus:outline-none"
          >
            <option value="">Filter by market: all{districtId ? " in district" : ""}</option>
            {marketsForDistrict.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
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
            title={
              districtId || marketId
                ? "No reported prices for this commodity in the selected area."
                : "No reported prices for this commodity yet."
            }
          />
        )}
        {!loading && !error && result && result.observations.length > 0 && (
          <>
            <AgriPriceTable observations={result.observations} showMarket showCommodity={false} />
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

      <div className="mt-6 flex flex-wrap gap-4 text-sm">
        <Link to={`/agri/compare?commodity_id=${commodityId}`} className="font-medium text-leaf-700 hover:underline">
          Compare across markets →
        </Link>
        <Link to={`/agri/history?commodity_id=${commodityId}`} className="font-medium text-leaf-700 hover:underline">
          View price history →
        </Link>
      </div>

      <AgriAttribution className="mt-8" />
    </div>
  );
}
