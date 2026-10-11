import { Link } from "react-router-dom";
import { formatQuantity } from "../utils/format";
import { FavoriteButton } from "./FavoriteButton";

export function ProductCard({ product }) {
  return (
    <Link
      to={`/products/${product.id}`}
      className="group relative rounded-xl border border-gray-200 bg-white p-4 transition-shadow hover:shadow-md focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500"
    >
      <FavoriteButton productId={product.id} className="absolute right-2 top-2" />
      <p className="pr-6 font-medium text-gray-900 group-hover:text-emerald-700">{product.name}</p>
      <p className="mt-1 text-sm text-gray-500">{formatQuantity(product.quantity, product.unit)}</p>
      {product.brand && <p className="mt-1 text-xs text-gray-400">{product.brand}</p>}
    </Link>
  );
}
