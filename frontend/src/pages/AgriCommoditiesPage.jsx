import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { CommodityEmoji } from "../components/CommodityEmoji";
import { EmptyState } from "../components/EmptyState";
import { useAgriDashboardSummary } from "../context/AgriDashboardSummaryContext";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { listCommodities } from "../services/agri";
import { toUserMessage } from "../utils/errorMessage";
import { describeIngestionState } from "../utils/ingestionState";

export function AgriCommoditiesPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const search = searchParams.get("search") ?? "";
  const debouncedSearch = useDebouncedValue(search, 300);
  const sort = searchParams.get("sort") ?? "name";

  const [commodities, setCommodities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  // Shared/cached dashboard summary (see AgriDashboardSummaryContext) — used
  // only to tell "no data has been loaded into this deployment at all"
  // apart from "a real catalog exists, your search just matched nothing,"
  // which otherwise look identical as an empty commodities list.
  const { summary } = useAgriDashboardSummary();
  const ingestionNotice = summary ? describeIngestionState(summary) : null;

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    listCommodities({ search: debouncedSearch })
      .then((data) => !cancelled && setCommodities(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [debouncedSearch]);

  const sorted = useMemo(() => {
    const copy = [...commodities];
    if (sort === "most-markets") copy.sort((a, b) => b.market_count - a.market_count || a.name.localeCompare(b.name));
    else if (sort === "fewest-markets") copy.sort((a, b) => a.market_count - b.market_count || a.name.localeCompare(b.name));
    else copy.sort((a, b) => a.name.localeCompare(b.name));
    return copy;
  }, [commodities, sort]);

  function handleSortChange(value) {
    const next = new URLSearchParams(searchParams);
    if (value && value !== "name") next.set("sort", value);
    else next.delete("sort");
    setSearchParams(next);
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-xl font-semibold text-leaf-900">Commodities</h1>
      <p className="mt-1 text-sm text-leaf-900/50">Agricultural commodities with reported mandi prices in Karnataka.</p>

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-4 flex flex-col gap-3 sm:flex-row">
        <input
          type="search"
          value={search}
          onChange={(e) => {
            const next = new URLSearchParams(searchParams);
            if (e.target.value) next.set("search", e.target.value);
            else next.delete("search");
            setSearchParams(next);
          }}
          placeholder="Search commodities (e.g. Onion)..."
          className="w-full rounded-md border border-cream-300 px-3.5 py-2 text-sm text-leaf-900 placeholder:text-leaf-900/40 focus:border-leaf-500 focus:outline-none sm:max-w-sm"
        />
        <select
          value={sort}
          onChange={(e) => handleSortChange(e.target.value)}
          className="w-full rounded-md border border-cream-300 bg-white px-3 py-2 text-sm text-leaf-900/70 focus:border-leaf-500 focus:outline-none sm:max-w-xs"
        >
          <option value="name">Sort: name (A–Z)</option>
          <option value="most-markets">Sort: most markets reporting</option>
          <option value="fewest-markets">Sort: fewest markets reporting</option>
        </select>
      </div>

      <div className="mt-6">
        {loading && <Spinner label="Loading commodities..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load commodities.")} />}
        {!loading && !error && commodities.length === 0 && ingestionNotice && (
          <EmptyState title={ingestionNotice.title} description={ingestionNotice.description} />
        )}
        {!loading && !error && commodities.length === 0 && !ingestionNotice && (
          <EmptyState title={search ? `No commodities matched "${search}".` : "No commodities found."} />
        )}
        {!loading && !error && commodities.length > 0 && (
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {sorted.map((c) => (
              <li key={c.id}>
                <Link
                  to={`/agri/commodities/${c.id}`}
                  className="block rounded-xl border border-cream-200 bg-white p-4 transition hover:-translate-y-0.5 hover:border-leaf-300 hover:shadow-sm"
                >
                  <p className="font-medium text-leaf-900">
                    <CommodityEmoji name={c.name} />
                    {c.name}
                  </p>
                  <p className="mt-1 text-xs text-leaf-900/50">{c.market_count} market{c.market_count === 1 ? "" : "s"}</p>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>

      <AgriAttribution className="mt-8" />
    </div>
  );
}
