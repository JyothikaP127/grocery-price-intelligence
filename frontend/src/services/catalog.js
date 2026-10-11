// Thin wrappers around apiClient for catalog/price data. Pages call these,
// never apiClient directly, and never re-derive business rules (lowest
// price, availability, etc.) that the backend already computed — the
// backend stays the source of truth (per docs/ARCHITECTURE.md).
import { apiClient } from "../api/client";

function buildQuery(params) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") query.set(key, value);
  }
  const qs = query.toString();
  return qs ? `?${qs}` : "";
}

// Categories and areas change rarely (admin-managed, not per-user), so a
// simple in-memory cache avoids re-fetching them on every page/component —
// without pretending to be a general-purpose cache layer this app doesn't need yet.
let categoriesCache = null;
let areasCache = null;
let priceSourcesCache = null;

export async function listCategories() {
  if (!categoriesCache) categoriesCache = apiClient.get("/categories");
  try {
    return await categoriesCache;
  } catch (err) {
    categoriesCache = null; // don't cache a failure
    throw err;
  }
}

export async function listAreas() {
  if (!areasCache) areasCache = apiClient.get("/areas");
  try {
    return await areasCache;
  } catch (err) {
    areasCache = null;
    throw err;
  }
}

export async function listPriceSources() {
  if (!priceSourcesCache) priceSourcesCache = apiClient.get("/price-sources");
  try {
    return await priceSourcesCache;
  } catch (err) {
    priceSourcesCache = null;
    throw err;
  }
}

export function searchProducts({ search, categoryId, offset = 0, limit = 24 } = {}) {
  const qs = buildQuery({ search, category_id: categoryId, offset, limit });
  return apiClient.get(`/products${qs}`);
}

export function getProduct(productId) {
  return apiClient.get(`/products/${productId}`);
}

export function comparePrices({ productId, areaId }) {
  const qs = buildQuery({ product_id: productId, area_id: areaId });
  return apiClient.get(`/prices/compare${qs}`);
}

export function getPriceHistory({ productId, areaId, sourceId, limit = 200 }) {
  const qs = buildQuery({ product_id: productId, area_id: areaId, source_id: sourceId, limit });
  return apiClient.get(`/prices${qs}`);
}
