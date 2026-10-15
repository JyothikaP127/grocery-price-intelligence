import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { AgriPriceTable } from "../components/AgriPriceTable";
import { AgriWatchButton } from "../components/AgriWatchButton";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { getLatestPrices, listCommodities } from "../services/agri";
import { toUserMessage } from "../utils/errorMessage";

const PAGE_SIZE = 25;

export function AgriCommodityDetailPage() {
  const { id } = useParams();
  const commodityId = Number(id);

  const [commodity, setCommodity] = useState(null);
  const [result, setResult] = useState(null);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    listCommodities()
      .then((list) => !cancelled && setCommodity(list.find((c) => c.id === commodityId) ?? null))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [commodityId]);

  // Same reasoning as AgriMarketDetailPage: a direct id change (URL edit,
  // back/forward) reuses this component instance, so a stale offset from
  // a previous commodity's page 2+ must not leak into the new one.
  useEffect(() => {
    setOffset(0);
  }, [commodityId]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getLatestPrices({ commodityId, limit: PAGE_SIZE, offset })
      .then((data) => !cancelled && setResult(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [commodityId, offset]);

  const hasNext = result ? offset + PAGE_SIZE < result.total : false;
  const hasPrev = offset > 0;

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <Link to="/agri/commodities" className="text-sm text-leaf-900/50 hover:text-leaf-700">
        ← All commodities
      </Link>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-leaf-900">{commodity?.name ?? "Commodity"}</h1>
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

      <div className="mt-6">
        {loading && <Spinner label="Loading prices..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load prices.")} />}
        {!loading && !error && result && result.observations.length === 0 && (
          <EmptyState title="No reported prices for this commodity yet." />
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
