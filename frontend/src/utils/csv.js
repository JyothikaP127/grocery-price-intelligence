// Client-side CSV export only — no backend endpoint. Exports exactly the
// real observations already returned by the API for the current
// selection/filters; never fabricates or interpolates a row.

// RFC 4180-ish escaping: a field containing a comma, double quote, or any
// line break gets wrapped in quotes, with internal quotes doubled.
function escapeCsvField(value) {
  if (value == null) return "";
  const str = String(value);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function toCsv(rows, columns) {
  const header = columns.map((c) => escapeCsvField(c.label)).join(",");
  const lines = rows.map((row) => columns.map((c) => escapeCsvField(c.value(row))).join(","));
  return [header, ...lines].join("\r\n");
}

export function slugify(name) {
  return String(name ?? "export")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "") || "export";
}

export function downloadCsv(filename, csvString) {
  // Leading BOM so Excel (a very likely consumer of a mandi-prices export)
  // detects UTF-8 instead of guessing a local codepage and mangling
  // non-ASCII characters in commodity/market names.
  const blob = new Blob(["﻿", csvString], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

const OBSERVATION_COLUMNS = [
  { label: "Commodity", value: (r) => r.commodity?.name },
  { label: "Market", value: (r) => r.market?.name },
  { label: "District", value: (r) => r.district?.name },
  { label: "Variety", value: (r) => r.variety },
  { label: "Grade", value: (r) => r.grade },
  { label: "Reporting date", value: (r) => r.arrival_date },
  { label: "Min price", value: (r) => r.min_price },
  { label: "Max price", value: (r) => r.max_price },
  { label: "Modal price", value: (r) => r.modal_price },
  { label: "Flagged anomalous", value: (r) => (r.is_anomalous ? "yes" : "no") },
  { label: "Anomaly reason", value: (r) => r.anomaly_reason },
];

export function observationsToCsv(observations) {
  return toCsv(observations, OBSERVATION_COLUMNS);
}

const HISTORY_COLUMNS = [
  { label: "Reporting date", value: (r) => r.arrival_date },
  { label: "Min price", value: (r) => r.min_price },
  { label: "Max price", value: (r) => r.max_price },
  { label: "Modal price", value: (r) => r.modal_price },
  { label: "Flagged anomalous", value: (r) => (r.is_anomalous ? "yes" : "no") },
];

export function historyToCsv(series) {
  return toCsv(series, HISTORY_COLUMNS);
}
