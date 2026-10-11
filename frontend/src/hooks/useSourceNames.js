import { useEffect, useState } from "react";
import { listPriceSources } from "../services/catalog";

// A map of source_id -> name, for labeling chart lines / tables that only
// carry source_id. Price sources are cached by the service layer already.
export function useSourceNames() {
  const [sourceNameById, setSourceNameById] = useState(new Map());
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    listPriceSources()
      .then((sources) => {
        if (cancelled) return;
        setSourceNameById(new Map(sources.map((s) => [s.id, s.name])));
      })
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  return { sourceNameById, loading };
}
