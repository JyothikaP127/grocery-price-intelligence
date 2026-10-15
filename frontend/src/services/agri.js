// Thin wrappers over apiClient for the agricultural read API
// (docs/AGRI_API_CONTRACT.md). Same idiom as services/catalog.js — pages
// never call apiClient directly, and never re-derive anything the backend
// already computed (freshness, anomaly flags, pagination totals).
import { apiClient } from "../api/client";

function buildQuery(params) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") query.set(key, value);
  }
  const qs = query.toString();
  return qs ? `?${qs}` : "";
}

export function listDistricts() {
  return apiClient.get("/agri/districts").then((d) => d.districts);
}

export function listMarkets({ districtId } = {}) {
  const qs = buildQuery({ district_id: districtId });
  return apiClient.get(`/agri/markets${qs}`).then((d) => d.markets);
}

export function listCommodities({ search } = {}) {
  const qs = buildQuery({ search });
  return apiClient.get(`/agri/commodities${qs}`).then((d) => d.commodities);
}

export function getLatestPrices({ districtId, marketId, commodityId, limit = 50, offset = 0 } = {}) {
  const qs = buildQuery({
    district_id: districtId, market_id: marketId, commodity_id: commodityId, limit, offset,
  });
  return apiClient.get(`/agri/prices/latest${qs}`);
}

const EXPORT_PAGE_SIZE = 200; // the API's own hard max per request
const EXPORT_ROW_CAP = 2000; // sanity cap so a CSV export can't loop indefinitely

// Fetches every observation matching the given filters (not just one page)
// by paging through /agri/prices/latest at its max page size, for CSV
// export. Capped at EXPORT_ROW_CAP real rows — never fabricates rows to
// pad past that cap; `truncated` tells the caller whether more existed.
export async function fetchAllLatestPrices({ districtId, marketId, commodityId } = {}) {
  let offset = 0;
  let total = Infinity;
  const rows = [];
  while (offset < total && rows.length < EXPORT_ROW_CAP) {
    const data = await getLatestPrices({ districtId, marketId, commodityId, limit: EXPORT_PAGE_SIZE, offset });
    rows.push(...data.observations);
    total = data.total;
    offset += EXPORT_PAGE_SIZE;
  }
  return { rows: rows.slice(0, EXPORT_ROW_CAP), total, truncated: total > EXPORT_ROW_CAP };
}

export function getPriceHistory({ commodityId, marketId, fromDate, toDate } = {}) {
  const qs = buildQuery({
    commodity_id: commodityId, market_id: marketId, from_date: fromDate, to_date: toDate,
  });
  return apiClient.get(`/agri/prices/history${qs}`);
}

export function compareMarkets({ commodityId, arrivalDate } = {}) {
  const qs = buildQuery({ commodity_id: commodityId, arrival_date: arrivalDate });
  return apiClient.get(`/agri/compare/markets${qs}`);
}

export function compareCommodities({ marketId, arrivalDate } = {}) {
  const qs = buildQuery({ market_id: marketId, arrival_date: arrivalDate });
  return apiClient.get(`/agri/compare/commodities${qs}`);
}

export function getDashboardSummary() {
  return apiClient.get("/agri/dashboard/summary");
}

export function getFreshness() {
  return apiClient.get("/agri/meta/freshness");
}

export function listWatchlist() {
  return apiClient.get("/agri/watchlist");
}

export function addWatchlistItem({ watchType, commodityId = null, marketId = null }) {
  return apiClient.post("/agri/watchlist", {
    watch_type: watchType, commodity_id: commodityId, market_id: marketId,
  });
}

export function removeWatchlistItem(itemId) {
  return apiClient.delete(`/agri/watchlist/${itemId}`);
}
