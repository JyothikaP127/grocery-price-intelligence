import { useEffect, useState } from "react";
import { comparePrices } from "../services/catalog";

export function usePriceComparison(productId, areaId) {
  const [comparison, setComparison] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!productId || !areaId) {
      setComparison(null);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    comparePrices({ productId, areaId })
      .then((data) => !cancelled && setComparison(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [productId, areaId]);

  return { comparison, loading, error };
}
