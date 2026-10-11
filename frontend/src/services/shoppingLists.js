// Shopping lists + basket estimate/compare — all authenticated, all backend
// is source of truth. The frontend never computes totals or picks "the
// cheapest source" itself; it only renders what these endpoints return.
import { apiClient } from "../api/client";

export function listShoppingLists() {
  return apiClient.get("/shopping-lists");
}

export function createShoppingList(name) {
  return apiClient.post("/shopping-lists", { name });
}

export function getShoppingList(listId) {
  return apiClient.get(`/shopping-lists/${listId}`);
}

export function renameShoppingList(listId, name) {
  return apiClient.patch(`/shopping-lists/${listId}`, { name });
}

export function deleteShoppingList(listId) {
  return apiClient.delete(`/shopping-lists/${listId}`);
}

export function addItem(listId, productId, quantity = 1) {
  return apiClient.post(`/shopping-lists/${listId}/items`, { product_id: productId, quantity });
}

export function updateItemQuantity(listId, itemId, quantity) {
  return apiClient.patch(`/shopping-lists/${listId}/items/${itemId}`, { quantity });
}

export function removeItem(listId, itemId) {
  return apiClient.delete(`/shopping-lists/${listId}/items/${itemId}`);
}

export function estimateShoppingList(listId, areaId, sourceId) {
  const qs = new URLSearchParams({ area_id: areaId });
  if (sourceId) qs.set("source_id", sourceId);
  return apiClient.get(`/shopping-lists/${listId}/estimate?${qs.toString()}`);
}

export function compareShoppingList(listId, areaId) {
  const qs = new URLSearchParams({ area_id: areaId });
  return apiClient.get(`/shopping-lists/${listId}/compare?${qs.toString()}`);
}
