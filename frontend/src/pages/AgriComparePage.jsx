import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { AnomalyBadge } from "../components/AnomalyBadge";
import { CommodityEmoji } from "../components/CommodityEmoji";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { compareCommodities, compareMarkets } from "../services/agri";
import { toUserMessage } from "../utils/errorMessage";
import { formatDate, formatPrice } from "../utils/format";

// Takes EITHER commodity_id (-> markets comparison) OR market_id (->
// commodities comparison), mirroring the two /agri/compare/* endpoints.
// Results are shown as "reported modal price" entries, never framed as a
// deal/offer — this is wholesale mandi data, not a place to "buy".
export function AgriComparePage() {
  const [searchParams] = useSearchParams();
  const commodityId = searchParams.get("commodity_id") ? Number(searchParams.get("commodity_id")) : null;
  const marketId = searchParams.get("market_id") ? Number(searchParams.get("market_id")) : null;

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(Boolean(commodityId || marketId));
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!commodityId && !marketId) {
      setResult(null);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    const call = commodityId ? compareMarkets({ commodityId }) : compareCommodities({ marketId });
    call
      .then((data) => !cancelled && setResult(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [commodityId, marketId]);

  if (!commodityId && !marketId) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <h1 className="text-xl font-semibold text-leaf-900">Compare mandi prices</h1>
        <p className="mt-2 text-sm text-leaf-900/50">
          Open this from a commodity page (compare across markets) or a market page (compare across
          commodities).
        </p>
        <Link to="/agri" className="mt-4 inline-block font-medium text-leaf-700 hover:underline">
          ← Back to dashboard
        </Link>
      </div>
    );
  }

  const isMarketCompare = Boolean(commodityId);
  const rows = isMarketCompare ? result?.markets : result?.commodities;

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-xl font-semibold text-leaf-900">
        {isMarketCompare && <CommodityEmoji name={result?.commodity?.name} className="text-2xl" />}
        {isMarketCompare ? `${result?.commodity?.name ?? "Commodity"} — across markets` : `${result?.market?.name ?? "Market"} — across commodities`}
      </h1>
      {result?.arrival_date && <p className="mt-1 text-sm text-leaf-900/50">Reported on {formatDate(result.arrival_date)}</p>}

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-6">
        {loading && <Spinner label="Loading comparison..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load comparison.")} />}
        {!loading && !error && result && (!rows || rows.length === 0) && (
          <EmptyState title="No reported observations for this selection yet." />
        )}
        {!loading && !error && rows && rows.length > 0 && (
          <div className="overflow-x-auto rounded-xl border border-cream-200 bg-white">
            <table className="w-full min-w-[480px] border-collapse text-sm">
              <thead>
                <tr className="border-b border-cream-200 text-left text-xs font-semibold uppercase tracking-wide text-leaf-900/50">
                  <th className="px-4 py-2">{isMarketCompare ? "Market" : "Commodity"}</th>
                  <th className="px-4 py-2">Variety / Grade</th>
                  <th className="px-4 py-2 text-right">Modal price</th>
                  <th className="px-4 py-2"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-cream-100">
                {rows.map((row, i) => {
                  const entity = isMarketCompare ? row.market : row.commodity;
                  const linkTo = isMarketCompare ? `/agri/markets/${entity.id}` : `/agri/commodities/${entity.id}`;
                  return (
                    <tr key={`${entity.id}-${row.variety}-${row.grade}-${i}`} className={row.is_anomalous ? "bg-turmeric-50/60" : ""}>
                      <td className="px-4 py-2 font-medium text-leaf-900">
                        <Link to={linkTo} className="hover:text-leaf-700 hover:underline">
                          {!isMarketCompare && <CommodityEmoji name={entity.name} />}
                          {entity.name}
                        </Link>
                      </td>
                      <td className="px-4 py-2 text-leaf-900/60">
                        {row.variety || "—"}
                        {row.grade ? ` / ${row.grade}` : ""}
                      </td>
                      <td className="px-4 py-2 text-right font-semibold text-leaf-900">{formatPrice(row.modal_price)}</td>
                      <td className="px-4 py-2">{row.is_anomalous && <AnomalyBadge reason="modal_outside_min_max" />}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <p className="mt-4 text-xs text-leaf-900/40">
        Reported wholesale (mandi) modal prices only — not a recommendation of where to buy or sell, and not a
        real-time feed.
      </p>

      <AgriAttribution className="mt-6" />
    </div>
  );
}
