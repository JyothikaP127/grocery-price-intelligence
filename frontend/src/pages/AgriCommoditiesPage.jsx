import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { getDashboardSummary, listCommodities } from "../services/agri";
import { toUserMessage } from "../utils/errorMessage";
import { describeIngestionState } from "../utils/ingestionState";

export function AgriCommoditiesPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const search = searchParams.get("search") ?? "";
  const debouncedSearch = useDebouncedValue(search, 300);

  const [commodities, setCommodities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  // Needed to tell "no data has been loaded into this deployment at all"
  // apart from "a real catalog exists, your search just matched nothing" —
  // both look identical as an empty commodities list on their own.
  const [ingestionNotice, setIngestionNotice] = useState(null);

  useEffect(() => {
    let cancelled = false;
    getDashboardSummary()
      .then((data) => !cancelled && setIngestionNotice(describeIngestionState(data)))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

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

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-xl font-semibold text-gray-900">Commodities</h1>
      <p className="mt-1 text-sm text-gray-500">Agricultural commodities with reported mandi prices in Karnataka.</p>

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-4 max-w-sm">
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
          className="w-full rounded-md border border-gray-300 px-3.5 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-emerald-500 focus:outline-none"
        />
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
            {commodities.map((c) => (
              <li key={c.id}>
                <Link
                  to={`/agri/commodities/${c.id}`}
                  className="block rounded-xl border border-gray-200 bg-white p-4 hover:border-emerald-300"
                >
                  <p className="font-medium text-gray-900">{c.name}</p>
                  <p className="mt-1 text-xs text-gray-500">{c.market_count} market{c.market_count === 1 ? "" : "s"}</p>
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
