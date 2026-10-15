// Required disclosure per docs/AGRI_API_CONTRACT.md §4. The CC BY-NC-SA
// 4.0 terms are a project constraint (non-commercial, attribution,
// share-alike), not a resolved legal guarantee — this copy must not claim
// otherwise.
export function AgriAttribution({ className = "" }) {
  return (
    <p className={`text-xs text-leaf-900/40 ${className}`}>
      Price data retrieved via the community{" "}
      <a
        href="https://github.com/shrinivas-sn/mandi-api"
        target="_blank"
        rel="noreferrer"
        className="underline hover:text-leaf-900/70"
      >
        Mandi Price API
      </a>
      , used under its CC BY-NC-SA 4.0 licence — non-commercial, academic use. That API's underlying data
      originates from the Government of India's data.gov.in open data portal. These are reported agricultural
      market (mandi) wholesale prices, not retail or consumer prices.
    </p>
  );
}
