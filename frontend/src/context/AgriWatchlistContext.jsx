import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { addWatchlistItem, listWatchlist, removeWatchlistItem } from "../services/agri";
import { useAuth } from "./AuthContext";

const AgriWatchlistContext = createContext(null);

// Same idiom as FavoritesContext: fetch the authenticated user's watchlist
// once, not per-button. Unlike favorites, ADD is not optimistic — a
// watchlist item's identity (for later removal) is the server-assigned
// id, so there's no safe temporary id to show before the POST resolves.
// REMOVE is optimistic (rolled back on failure), since the id is already
// known client-side.
export function AgriWatchlistProvider({ children }) {
  const { status } = useAuth();
  const [items, setItems] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const toggledSinceFetchStarted = useRef(false);

  useEffect(() => {
    toggledSinceFetchStarted.current = false;
    if (status !== "authenticated") {
      setItems([]);
      setLoaded(false);
      return;
    }
    let cancelled = false;
    listWatchlist()
      .then((data) => {
        if (cancelled || toggledSinceFetchStarted.current) return;
        setItems(data);
      })
      .finally(() => !cancelled && setLoaded(true));
    return () => {
      cancelled = true;
    };
  }, [status]);

  const findItem = useCallback(
    (watchType, commodityId, marketId) =>
      items.find(
        (i) =>
          i.watch_type === watchType &&
          (i.commodity?.id ?? null) === (commodityId ?? null) &&
          (i.market?.id ?? null) === (marketId ?? null),
      ),
    [items],
  );

  const isWatched = useCallback(
    (watchType, commodityId, marketId) => Boolean(findItem(watchType, commodityId, marketId)),
    [findItem],
  );

  const toggleWatch = useCallback(
    async (watchType, commodityId, marketId) => {
      toggledSinceFetchStarted.current = true;
      const existing = findItem(watchType, commodityId, marketId);

      if (existing) {
        setItems((prev) => prev.filter((i) => i.id !== existing.id));
        try {
          await removeWatchlistItem(existing.id);
        } catch (err) {
          setItems((prev) => [...prev, existing]); // roll back
          throw err;
        }
        return;
      }

      const created = await addWatchlistItem({ watchType, commodityId, marketId });
      setItems((prev) => [...prev, created]);
    },
    [findItem],
  );

  const removeItem = useCallback(async (itemId) => {
    toggledSinceFetchStarted.current = true;
    const existing = items.find((i) => i.id === itemId);
    setItems((prev) => prev.filter((i) => i.id !== itemId));
    try {
      await removeWatchlistItem(itemId);
    } catch (err) {
      if (existing) setItems((prev) => [...prev, existing]);
      throw err;
    }
  }, [items]);

  return (
    <AgriWatchlistContext.Provider value={{ items, isWatched, toggleWatch, removeItem, loaded }}>
      {children}
    </AgriWatchlistContext.Provider>
  );
}

export function useAgriWatchlist() {
  const ctx = useContext(AgriWatchlistContext);
  if (!ctx) throw new Error("useAgriWatchlist must be used within an AgriWatchlistProvider");
  return ctx;
}
