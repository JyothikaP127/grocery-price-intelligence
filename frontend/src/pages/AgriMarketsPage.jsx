import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AgriFreshnessBanner } from "../components/AgriFreshnessBanner";
import { AgriAttribution } from "../components/AgriAttribution";
import { CrawlStatusBadge } from "../components/CrawlStatusBadge";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { EmptyState } from "../components/EmptyState";
import { useAgriDashboardSummary } from "../context/AgriDashboardSummaryContext";
import { useAgriDistricts } from "../hooks/useAgriDistricts";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { listMarkets } from "../services/agri";
import { toUserMessage } from "../utils/errorMessage";
import { describeIngestionState } from "../utils/ingestionState";

// Lower rank = more reliable data = sorts first under "Status (most
// reliable first)". Unrecognized/missing status falls in with "pending".
const STATUS_RANK = { completed: 0, partial: 1, pending: 2, failed: 3 };

// The full Karnataka market list is small (dozens, not thousands) — the
// district filter is a real server-side query, but free-text search within
// the result is just a client-side filter on that already-small list
// rather than a separate server round trip.
export function AgriMarketsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const districtId = searchParams.get("district_id") ? Number(searchParams.get("district_id")) : null;
  const sort = searchParams.get("sort") ?? "name";
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search, 200);

  const { districts } = useAgriDistricts();
  const [markets, setMarkets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  // Shared/cached dashboard summary (see AgriDashboardSummaryContext).
  const { summary } = useAgriDashboardSummary();
  const ingestionNotice = summary ? describeIngestionState(summary) : null;

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    listMarkets({ districtId })
      .then((data) => !cancelled && setMarkets(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [districtId]);

  const filtered = useMemo(() => {
    const term = debouncedSearch.trim().toLowerCase();
    const base = term ? markets.filter((m) => m.name.toLowerCase().includes(term)) : markets;
    const sorted = [...base];
    if (sort === "status") {
      sorted.sort(
        (a, b) =>
          (STATUS_RANK[a.crawl_status] ?? STATUS_RANK.pending) - (STATUS_RANK[b.crawl_status] ?? STATUS_RANK.pending) ||
          a.name.localeCompare(b.name),
      );
    } else if (sort === "district") {
      sorted.sort((a, b) => (a.district?.name ?? "").localeCompare(b.district?.name ?? "") || a.name.localeCompare(b.name));
    } else {
      sorted.sort((a, b) => a.name.localeCompare(b.name));
    }
    return sorted;
  }, [markets, debouncedSearch, sort]);

  function handleDistrictChange(value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set("district_id", value);
    else next.delete("district_id");
    setSearchParams(next);
  }

  function handleSortChange(value) {
    const next = new URLSearchParams(searchParams);
    if (value && value !== "name") next.set("sort", value);
    else next.delete("sort");
    setSearchParams(next);
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <h1 className="text-xl font-semibold text-leaf-900">Karnataka markets (APMCs)</h1>
      <p className="mt-1 text-sm text-leaf-900/50">Wholesale mandi markets we have reported price data for.</p>

      <div className="mt-4">
        <AgriFreshnessBanner />
      </div>

      <div className="mt-4 flex flex-col gap-3 sm:flex-row">
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Filter by market name..."
          className="w-full rounded-md border border-cream-300 px-3.5 py-2 text-sm text-leaf-900 placeholder:text-leaf-900/40 focus:border-leaf-500 focus:outline-none sm:max-w-xs"
        />
        <select
          value={districtId ?? ""}
          onChange={(e) => handleDistrictChange(e.target.value)}
          className="w-full rounded-md border border-cream-300 bg-white px-3 py-2 text-sm text-leaf-900/70 focus:border-leaf-500 focus:outline-none sm:max-w-xs"
        >
          <option value="">All districts</option>
          {districts.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name} ({d.market_count})
            </option>
          ))}
        </select>
        <select
          value={sort}
          onChange={(e) => handleSortChange(e.target.value)}
          className="w-full rounded-md border border-cream-300 bg-white px-3 py-2 text-sm text-leaf-900/70 focus:border-leaf-500 focus:outline-none sm:max-w-xs"
        >
          <option value="name">Sort: name (A–Z)</option>
          <option value="status">Sort: status (most reliable first)</option>
          <option value="district">Sort: district</option>
        </select>
      </div>

      <div className="mt-6">
        {loading && <Spinner label="Loading markets..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load markets.")} />}
        {!loading && !error && filtered.length === 0 && ingestionNotice && (
          <EmptyState title={ingestionNotice.title} description={ingestionNotice.description} />
        )}
        {!loading && !error && filtered.length === 0 && !ingestionNotice && (
          <EmptyState title="No markets matched." description="Try a different district or search term." />
        )}
        {!loading && !error && filtered.length > 0 && (
          <ul className="divide-y divide-cream-100 rounded-xl border border-cream-200 bg-white">
            {filtered.map((m) => (
              <li key={m.id}>
                <Link
                  to={`/agri/markets/${m.id}`}
                  className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-cream-100"
                >
                  <div>
                    <p className="font-medium text-leaf-900">{m.name}</p>
                    {m.district && <p className="text-xs text-leaf-900/50">{m.district.name} district</p>}
                  </div>
                  <CrawlStatusBadge status={m.crawl_status} />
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
