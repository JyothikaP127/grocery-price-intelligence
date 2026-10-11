import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { addFavorite, listFavorites, removeFavorite } from "../services/favorites";
import { useAuth } from "./AuthContext";

const FavoritesContext = createContext(null);

// Fetches the authenticated user's favorite product ids ONCE (not per
// ProductCard — that would be an API call per card in a grid) and exposes
// optimistic toggle(). The backend is still the source of truth: a failed
// toggle rolls the optimistic change back.
export function FavoritesProvider({ children }) {
  const { status } = useAuth();
  const [favoriteIds, setFavoriteIds] = useState(new Set());
  const [loaded, setLoaded] = useState(false);
  // If the user toggles a favorite before the initial fetch resolves (real
  // possibility under network latency — a fast click beats a slow GET),
  // the fetch must not land afterward and clobber the optimistic/confirmed
  // state with a now-stale snapshot.
  const toggledSinceFetchStarted = useRef(false);

  useEffect(() => {
    toggledSinceFetchStarted.current = false;
    if (status !== "authenticated") {
      setFavoriteIds(new Set());
      setLoaded(false);
      return;
    }
    let cancelled = false;
    listFavorites()
      .then((favorites) => {
        if (cancelled || toggledSinceFetchStarted.current) return;
        setFavoriteIds(new Set(favorites.map((f) => f.product_id)));
      })
      .finally(() => !cancelled && setLoaded(true));
    return () => {
      cancelled = true;
    };
  }, [status]);

  const isFavorite = useCallback((productId) => favoriteIds.has(productId), [favoriteIds]);

  const toggleFavorite = useCallback(
    async (productId) => {
      toggledSinceFetchStarted.current = true;
      const wasFavorite = favoriteIds.has(productId);

      setFavoriteIds((prev) => {
        const next = new Set(prev);
        if (wasFavorite) next.delete(productId);
        else next.add(productId);
        return next;
      });

      try {
        if (wasFavorite) await removeFavorite(productId);
        else await addFavorite(productId);
      } catch (err) {
        // Roll back the optimistic update on failure.
        setFavoriteIds((prev) => {
          const next = new Set(prev);
          if (wasFavorite) next.add(productId);
          else next.delete(productId);
          return next;
        });
        throw err;
      }
    },
    [favoriteIds],
  );

  return (
    <FavoritesContext.Provider value={{ isFavorite, toggleFavorite, loaded }}>
      {children}
    </FavoritesContext.Provider>
  );
}

export function useFavorites() {
  const ctx = useContext(FavoritesContext);
  if (!ctx) throw new Error("useFavorites must be used within a FavoritesProvider");
  return ctx;
}
