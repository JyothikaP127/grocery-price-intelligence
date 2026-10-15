// Anomalous rows (e.g. modal price outside the reported min/max range) are
// never hidden or silently corrected — they're stored and shown exactly as
// received, flagged so a viewer knows to treat that one figure with
// caution. See backend/app/services/agri_ingestion_service.py.
export function AnomalyBadge({ reason }) {
  return (
    <span
      title={reason ? `Flagged by our ingestion as: ${reason.replace(/_/g, " ")}` : "Flagged as anomalous"}
      className="inline-flex shrink-0 items-center gap-1 rounded-full bg-turmeric-100 px-2 py-0.5 text-xs font-medium text-turmeric-700"
    >
      ⚠ Flagged
    </span>
  );
}
