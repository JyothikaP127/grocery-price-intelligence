import { useId } from "react";
import { useArea } from "../context/AreaContext";

// Can legitimately appear more than once on a page at the same time (e.g.
// in the Navbar AND in page content) — useId() keeps each instance's
// label/select pairing valid instead of colliding on a hardcoded id.
export function AreaSelector({ label = "Area", className = "" }) {
  const { areas, areaId, setAreaId, loading } = useArea();
  const selectId = useId();

  return (
    <div className={className}>
      <label htmlFor={selectId} className="sr-only">
        {label}
      </label>
      <select
        id={selectId}
        data-testid="area-selector"
        value={areaId ?? ""}
        onChange={(e) => setAreaId(Number(e.target.value))}
        disabled={loading || areas.length === 0}
        className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm text-gray-700 focus:border-emerald-500 focus:outline-none disabled:opacity-50"
      >
        {loading && <option>Loading areas...</option>}
        {!loading &&
          areas.map((area) => (
            <option key={area.id} value={area.id}>
              {area.name}
            </option>
          ))}
      </select>
    </div>
  );
}
