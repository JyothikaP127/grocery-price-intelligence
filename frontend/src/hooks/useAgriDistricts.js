import { useEffect, useState } from "react";
import { listDistricts } from "../services/agri";

export function useAgriDistricts() {
  const [districts, setDistricts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    listDistricts()
      .then((data) => !cancelled && setDistricts(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  return { districts, loading, error };
}
