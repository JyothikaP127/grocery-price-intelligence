// Favorites — all authenticated, so apiClient's Bearer-header + refresh-on-401
// handling applies automatically. No logic here beyond building requests;
// the backend is the source of truth for what's favorited.
import { apiClient } from "../api/client";

export function listFavorites() {
  return apiClient.get("/favorites");
}

export function addFavorite(productId) {
  return apiClient.post(`/favorites/${productId}`);
}

export function removeFavorite(productId) {
  return apiClient.delete(`/favorites/${productId}`);
}

export function checkFavorite(productId) {
  return apiClient.get(`/favorites/${productId}/check`);
}
