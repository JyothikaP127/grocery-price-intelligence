import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { listAreas } from "../services/catalog";

const AreaContext = createContext(null);
const STORAGE_KEY = "grocery.selectedAreaId";

// The selected area is a plain UI preference, not a credential — persisting
// its id in localStorage is fine (unlike auth tokens, which never go here).
export function AreaProvider({ children }) {
  const [areas, setAreas] = useState([]);
  const [areaId, setAreaId] = useState(() => {
    const stored = localStorage.getItem(STORAGE_KEY);
    return stored ? Number(stored) : null;
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    listAreas()
      .then((data) => {
        if (cancelled) return;
        setAreas(data);
        setAreaId((current) => {
          if (current && data.some((a) => a.id === current)) return current;
          return data[0]?.id ?? null;
        });
      })
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (areaId) localStorage.setItem(STORAGE_KEY, String(areaId));
  }, [areaId]);

  const area = useMemo(() => areas.find((a) => a.id === areaId) ?? null, [areas, areaId]);

  return (
    <AreaContext.Provider value={{ areas, area, areaId, setAreaId, loading, error }}>
      {children}
    </AreaContext.Provider>
  );
}

export function useArea() {
  const ctx = useContext(AreaContext);
  if (!ctx) throw new Error("useArea must be used within an AreaProvider");
  return ctx;
}
