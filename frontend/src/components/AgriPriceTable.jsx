import { Link } from "react-router-dom";
import { AnomalyBadge } from "./AnomalyBadge";
import { CommodityEmoji } from "./CommodityEmoji";
import { formatDate, formatPrice } from "../utils/format";

// Shared table for a page of /agri/prices/latest observations. Shows
// whichever of market/commodity isn't already fixed by the page (a market
// detail page already knows its market, so it only needs the commodity
// column, and vice versa).
export function AgriPriceTable({ observations, showMarket = true, showCommodity = true }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[640px] border-collapse text-sm">
        <thead>
          <tr className="border-b border-cream-200 text-left text-xs font-semibold uppercase tracking-wide text-leaf-900/50">
            {showCommodity && <th className="py-2 pr-3">Commodity</th>}
            {showMarket && <th className="py-2 pr-3">Market</th>}
            <th className="py-2 pr-3">Variety / Grade</th>
            <th className="py-2 pr-3">Date</th>
            <th className="py-2 pr-3 text-right">Min</th>
            <th className="py-2 pr-3 text-right">Max</th>
            <th className="py-2 pr-3 text-right">Modal</th>
            <th className="py-2"></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-cream-100">
          {observations.map((obs) => (
            <tr key={obs.id} className={obs.is_anomalous ? "bg-turmeric-50/60" : ""}>
              {showCommodity && (
                <td className="py-2 pr-3 font-medium text-leaf-900">
                  <Link to={`/agri/commodities/${obs.commodity.id}`} className="hover:text-leaf-700 hover:underline">
                    <CommodityEmoji name={obs.commodity.name} />
                    {obs.commodity.name}
                  </Link>
                </td>
              )}
              {showMarket && (
                <td className="py-2 pr-3">
                  <Link to={`/agri/markets/${obs.market.id}`} className="hover:text-leaf-700 hover:underline">
                    {obs.market.name}
                  </Link>
                </td>
              )}
              <td className="py-2 pr-3 text-leaf-900/60">
                {obs.variety || "—"}
                {obs.grade ? ` / ${obs.grade}` : ""}
              </td>
              <td className="py-2 pr-3 text-leaf-900/60">{formatDate(obs.arrival_date)}</td>
              <td className="py-2 pr-3 text-right text-leaf-900/70">{formatPrice(obs.min_price)}</td>
              <td className="py-2 pr-3 text-right text-leaf-900/70">{formatPrice(obs.max_price)}</td>
              <td className="py-2 pr-3 text-right font-semibold text-leaf-900">{formatPrice(obs.modal_price)}</td>
              <td className="py-2">{obs.is_anomalous && <AnomalyBadge reason={obs.anomaly_reason} />}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
