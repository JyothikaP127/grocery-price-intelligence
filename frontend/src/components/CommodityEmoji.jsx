import { getCommodityEmoji } from "../utils/commodityVisual";

// Purely decorative — aria-hidden, since the real commodity name text
// always follows immediately and already carries the actual information.
export function CommodityEmoji({ name, className = "" }) {
  return (
    <span className={`mr-1 ${className}`} aria-hidden="true">
      {getCommodityEmoji(name)}
    </span>
  );
}
