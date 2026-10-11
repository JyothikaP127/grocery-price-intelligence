const currencyFormatters = new Map();

function currencyFormatter(currency) {
  if (!currencyFormatters.has(currency)) {
    currencyFormatters.set(
      currency,
      new Intl.NumberFormat("en-IN", { style: "currency", currency, maximumFractionDigits: 2 }),
    );
  }
  return currencyFormatters.get(currency);
}

export function formatPrice(price, currency = "INR") {
  const value = typeof price === "string" ? Number(price) : price;
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return currencyFormatter(currency).format(value);
}

export function formatQuantity(quantity, unit) {
  const value = typeof quantity === "string" ? Number(quantity) : quantity;
  if (value === null || value === undefined || Number.isNaN(value)) return unit;
  // Package sizes are entered as whole/clean numbers; trim trailing zeros
  // from the DB's NUMERIC string representation (e.g. "1.000" -> "1").
  const trimmed = Number.isInteger(value) ? value.toString() : value.toString().replace(/0+$/, "").replace(/\.$/, "");
  return `${trimmed} ${unit}`;
}

export function formatDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}

export function formatDateTime(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function pricePerNormalizedUnit(price, normalizedQuantity, normalizedUnit) {
  const p = typeof price === "string" ? Number(price) : price;
  const nq = typeof normalizedQuantity === "string" ? Number(normalizedQuantity) : normalizedQuantity;
  if (!p || !nq || !normalizedUnit) return null;
  const baseAmount = normalizedUnit === "g" ? 1000 : normalizedUnit === "ml" ? 1000 : null;
  if (!baseAmount) return null;
  const perBaseUnit = (p / nq) * baseAmount;
  const label = normalizedUnit === "g" ? "kg" : "litre";
  return { value: perBaseUnit, label };
}
