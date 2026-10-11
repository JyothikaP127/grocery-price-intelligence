import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useProduct } from "../hooks/useProduct";
import { useArea } from "../context/AreaContext";
import { useSourceNames } from "../hooks/useSourceNames";
import { AreaSelector } from "../components/AreaSelector";
import { PriceHistoryChart } from "../components/PriceHistoryChart";
import { Spinner } from "../components/Spinner";
import { ErrorMessage } from "../components/ErrorMessage";
import { DemoDataBanner } from "../components/DemoDataBanner";
import { getPriceHistory } from "../services/catalog";
import { toUserMessage } from "../utils/errorMessage";
import { formatQuantity } from "../utils/format";

export function PriceHistoryPage() {
  const { id } = useParams();
  const productId = Number(id);
  const [searchParams] = useSearchParams();
  const { areaId: contextAreaId, area, loading: areaLoading } = useArea();
  const areaId = searchParams.get("area_id") ? Number(searchParams.get("area_id")) : contextAreaId;

  const { product, loading: productLoading, error: productError } = useProduct(productId);
  const { sourceNameById } = useSourceNames();

  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!productId || !areaId) {
      setRows([]);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    getPriceHistory({ productId, areaId, limit: 200 })
      .then((data) => !cancelled && setRows(data))
      .catch((err) => !cancelled && setError(err))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [productId, areaId]);

  if (productLoading) return <Spinner label="Loading..." />;

  if (productError) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <ErrorMessage message={toUserMessage(productError, "Product not found.")} />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <Link to={`/products/${productId}`} className="text-sm text-gray-500 hover:text-emerald-700">
        ← Back to product
      </Link>

      <h1 className="mt-2 text-2xl font-bold text-gray-900">{product?.name} — price history</h1>
      <p className="mt-1 text-sm text-gray-500">
        {product && formatQuantity(product.quantity, product.unit)} · historical observations only, no
        predictions
      </p>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-gray-200 bg-white p-4">
        <h2 className="font-semibold text-gray-900">History in {areaLoading ? "..." : area?.name ?? "your area"}</h2>
        <div className="w-48">
          <AreaSelector />
        </div>
      </div>

      <div className="mt-4 rounded-xl border border-gray-200 bg-white p-4">
        {(loading || areaLoading) && <Spinner label="Loading price history..." />}
        {!loading && error && <ErrorMessage message={toUserMessage(error, "Unable to load price history.")} />}
        {!loading && !error && <PriceHistoryChart rows={rows} sourceNameById={sourceNameById} />}
      </div>

      <DemoDataBanner className="mt-3" />
    </div>
  );
}
