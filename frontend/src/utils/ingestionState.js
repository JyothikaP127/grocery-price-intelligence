// Phase 8 production follow-up: turns the dashboard summary's
// `ingestion_state` (sourced from the real latest AgriIngestionRun row,
// never guessed) into consistent, honest copy used across the dashboard,
// markets/commodities explorers, and anywhere else that needs to explain
// *why* there's no data — never blaming the upstream rate limit unless
// `rate_limited_during_last_run` actually says so.

export function describeIngestionState(summary) {
  if (!summary) return null;
  const { ingestion_state: state } = summary;

  if (state === "not_initialized") {
    return {
      tone: "info",
      title: "No agricultural data has been loaded yet.",
      description: "An administrator has not yet run the initial data ingestion for this deployment.",
    };
  }
  if (state === "running") {
    return {
      tone: "info",
      title: "A data ingestion run is currently in progress.",
      description: "Prices will appear here once it completes — this can take a while due to the upstream source's rate limit.",
    };
  }
  if (state === "failed") {
    return {
      tone: "warning",
      title: "The most recent ingestion run failed.",
      description: summary.last_ingestion_error
        ? `Reported error: ${summary.last_ingestion_error}`
        : "No further detail was recorded for this failure.",
    };
  }
  // succeeded or partial: real data exists (or did at some point). Coverage
  // completeness is a separate fact from run health — reported alongside.
  return null;
}

// Coverage copy for the dashboard's "N of M markets" panel — only reached
// once ingestion_state is succeeded/partial, i.e. real data exists.
export function describeCoverage(summary) {
  const { markets_completed, known_markets_total, full_coverage_achieved, rate_limited_during_last_run } = summary;
  if (full_coverage_achieved) {
    return { tone: "success", text: "Full coverage achieved." };
  }
  const reason = rate_limited_during_last_run
    ? "due to the upstream source's rate limit"
    : "upstream crawling is still in progress";
  return {
    tone: "warning",
    text: `Coverage is partial — some markets have not yet been fully crawled, ${reason}.`,
  };
}
