import { useState } from "react";
import { Link } from "react-router-dom";
import { AgriAttribution } from "../components/AgriAttribution";
import { CommodityEmoji } from "../components/CommodityEmoji";
import { EmptyState } from "../components/EmptyState";
import { useAgriWatchlist } from "../context/AgriWatchlistContext";

const TYPE_LABELS = {
  commodity: "Commodity",
  market: "Market",
  commodity_market_pair: "Commodity at market",
};

export function AgriWatchlistPage() {
  const { items, loaded, removeItem } = useAgriWatchlist();
  const [removingId, setRemovingId] = useState(null);

  async function handleRemove(id) {
    setRemovingId(id);
    try {
      await removeItem(id);
    } catch {
      // state rolled back by the context
    } finally {
      setRemovingId(null);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="text-xl font-semibold text-leaf-900">Your mandi watchlist</h1>
      <p className="mt-1 text-sm text-leaf-900/50">Commodities and markets you're tracking.</p>

      <div className="mt-6">
        {!loaded && <p className="text-sm text-leaf-900/50">Loading...</p>}
        {loaded && items.length === 0 && (
          <EmptyState
            title="Your watchlist is empty."
            description="Add a commodity or market from its page to track it here."
            action={
              <Link to="/agri/commodities" className="font-medium text-leaf-700 hover:underline">
                Browse commodities →
              </Link>
            }
          />
        )}
        {loaded && items.length > 0 && (
          <ul className="divide-y divide-cream-100 rounded-xl border border-cream-200 bg-white">
            {items.map((item) => (
              <li key={item.id} className="flex items-center justify-between gap-3 px-4 py-3">
                <div>
                  <p className="text-xs font-medium uppercase tracking-wide text-leaf-900/40">
                    {TYPE_LABELS[item.watch_type] ?? item.watch_type}
                  </p>
                  <p className="font-medium text-leaf-900">
                    {item.commodity && (
                      <Link to={`/agri/commodities/${item.commodity.id}`} className="hover:text-leaf-700 hover:underline">
                        <CommodityEmoji name={item.commodity.name} />
                        {item.commodity.name}
                      </Link>
                    )}
                    {item.commodity && item.market && " at "}
                    {item.market && (
                      <Link to={`/agri/markets/${item.market.id}`} className="hover:text-leaf-700 hover:underline">
                        {item.market.name}
                      </Link>
                    )}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleRemove(item.id)}
                  disabled={removingId === item.id}
                  className="rounded-md border border-cream-300 px-3 py-1.5 text-sm font-medium text-leaf-900/70 hover:bg-cream-100 disabled:opacity-50"
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      <AgriAttribution className="mt-8" />
    </div>
  );
}
