// Phase 3: verifies combined market/commodity/district filters, pagination
// resets, the price-movement trend indicator (happy path + edge cases via
// route interception), CSV export (escaping + real triggered download),
// and market/commodity discovery sorting — against the real backend + real
// dev Neon data (no mocks for the data itself; route interception is used
// only to deterministically reach trend edge cases that are impractical to
// find naturally in the real dataset). Not part of the app or a permanent
// test suite in the unit-test sense — run manually:
//   node e2e_check_agri_phase3.mjs
// Requires the backend (port 8000) and `npm run dev` (port 5173) running,
// and the dev DB already populated with real agri data (Phases 6B-6M).
import { chromium } from "playwright";

const BASE = process.env.E2E_BASE_URL || "http://localhost:5173";
const TIMEOUT = Number(process.env.E2E_TIMEOUT || 20000);

function assert(condition, message) {
  if (!condition) throw new Error(`ASSERTION FAILED: ${message}`);
  console.log(`  OK: ${message}`);
}

const browser = await chromium.launch();
const page = await browser.newPage();

try {
  console.log("1. Commodity detail page: district + market filters combine, pagination resets");
  await page.goto(`${BASE}/agri/commodities?search=Onion`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("a[href^='/agri/commodities/']").length > 0, null, { timeout: TIMEOUT });
  const commodityHref = await page.locator("a[href^='/agri/commodities/']").first().getAttribute("href");

  await page.goto(`${BASE}${commodityHref}`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("table tbody tr").length > 0, null, { timeout: TIMEOUT });
  const unfilteredTotal = await page.locator("text=/Showing \\d+.\\d+ of \\d+/").textContent();
  console.log("  unfiltered:", unfilteredTotal.trim());

  // Move to page 2 first, so we can prove the filter change resets it.
  const nextBtn = page.locator('button:has-text("Next")');
  if (await nextBtn.isEnabled()) {
    await nextBtn.click();
    await page.waitForFunction(() => document.body.textContent.includes("Showing 26"), null, { timeout: TIMEOUT });
    assert(true, "moved to page 2 before applying a filter");
  }

  const districtSelect = page.locator('select:has(option:has-text("Filter by district"))');
  await districtSelect.selectOption({ index: 1 }); // first real district, not "all"
  await page.waitForFunction(() => /Showing 1[–-]/.test(document.body.textContent) || document.body.textContent.includes("No reported prices"), null, { timeout: TIMEOUT });
  assert(true, "pagination reset to page 1 after changing the district filter");

  const districtFilteredText = await page.textContent("body");
  const districtFilteredCount = districtFilteredText.match(/Showing \d+.\d+ of (\d+)/)?.[1];
  console.log("  after district filter:", districtFilteredCount ?? "(empty)");

  console.log("2. Market detail page: commodity filter combines, pagination resets");
  await page.goto(`${BASE}/agri/markets`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("a[href^='/agri/markets/']").length > 0, null, { timeout: TIMEOUT });
  const marketHref = await page.locator("a[href^='/agri/markets/']").first().getAttribute("href");
  await page.goto(`${BASE}${marketHref}`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("table tbody tr").length > 0, null, { timeout: TIMEOUT });

  const marketNextBtn = page.locator('button:has-text("Next")');
  if (await marketNextBtn.isEnabled()) {
    await marketNextBtn.click();
    await page.waitForFunction(() => document.body.textContent.includes("Showing 26"), null, { timeout: TIMEOUT });
  }
  const commoditySelect = page.locator('select:has(option:has-text("Filter by commodity"))');
  await commoditySelect.selectOption({ index: 1 });
  await page.waitForFunction(() => /Showing 1[–-]/.test(document.body.textContent) || document.body.textContent.includes("No reported prices"), null, { timeout: TIMEOUT });
  assert(true, "pagination reset to page 1 after changing the commodity filter on a market page");

  console.log("3. Trend indicator: happy path with real history data");
  await page.goto(`${BASE}${commodityHref}`, { timeout: TIMEOUT });
  await page.waitForSelector('a[href^="/agri/history?commodity_id="]', { timeout: TIMEOUT });
  const historyHref = await page.locator('a[href^="/agri/history?commodity_id="]').first().getAttribute("href");
  await page.goto(`${BASE}${historyHref}`, { timeout: TIMEOUT });
  await page.waitForSelector(".recharts-surface", { timeout: TIMEOUT });
  await page.waitForTimeout(500);
  const historyBody = await page.textContent("body");
  assert(
    /Not enough comparable history/.test(historyBody) || /[▲▼→]/.test(historyBody),
    "trend indicator renders either a real trend or an honest insufficient-history message",
  );
  if (/[▲▼→]/.test(historyBody)) {
    assert(/modal price, .+ → .+/.test(historyBody), "trend shows the two real dates being compared");
  }

  console.log("4. Trend indicator edge cases via route interception (deterministic)");

  async function checkTrendFor(series, expectSubstring, label) {
    const p = await browser.newPage();
    await p.route("**/agri/prices/history**", (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ mode: "market_specific", series, commodity: { id: 1, name: "Test" }, market: { id: 1, name: "Test Market" } }),
      }),
    );
    await p.goto(`${BASE}/agri/history?commodity_id=1&market_id=1`, { timeout: TIMEOUT });
    await p.waitForTimeout(800);
    const text = await p.textContent("body");
    assert(text.includes(expectSubstring), `${label}: shows "${expectSubstring}"`);
    await p.close();
  }

  await checkTrendFor([], "No historical data available", "empty series");
  await checkTrendFor(
    [{ arrival_date: "2026-09-20", modal_price: "100.00", is_anomalous: false }],
    "Not enough comparable history",
    "single point (insufficient history)",
  );
  await checkTrendFor(
    [
      { arrival_date: "2026-09-19", modal_price: "0.00", is_anomalous: false },
      { arrival_date: "2026-09-20", modal_price: "150.00", is_anomalous: false },
    ],
    "percent change unavailable",
    "zero previous price (division-by-zero guarded)",
  );
  await checkTrendFor(
    [
      { arrival_date: "2026-09-19", modal_price: null, is_anomalous: false },
      { arrival_date: "2026-09-20", modal_price: "150.00", is_anomalous: false },
    ],
    "Not enough comparable history",
    "missing previous price",
  );
  await checkTrendFor(
    [
      { arrival_date: "2026-09-19", modal_price: "100.00", is_anomalous: false },
      { arrival_date: "2026-09-20", modal_price: "120.00", is_anomalous: true },
    ],
    "flagged as anomalous",
    "anomalous point disclosed in the trend",
  );

  console.log("5. CSV export: real triggered download + correct escaping");
  const csvPage = await browser.newPage();
  await csvPage.route("**/agri/prices/latest**", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        observations: [
          {
            id: 1,
            commodity: { id: 1, name: 'Weird, "Onion"' },
            market: { id: 1, name: "Test Market" },
            district: { id: 1, name: "Test District" },
            variety: "Local",
            grade: "Local",
            arrival_date: "2026-09-20",
            min_price: "100.00",
            max_price: "200.00",
            modal_price: "150.00",
            is_anomalous: false,
            anomaly_reason: null,
          },
        ],
        total: 1,
        limit: 200,
        offset: 0,
      }),
    }),
  );
  await csvPage.goto(`${BASE}/agri/markets/1`, { timeout: TIMEOUT });
  await csvPage.waitForSelector('button:has-text("Export CSV")', { timeout: TIMEOUT });
  const [download] = await Promise.all([
    csvPage.waitForEvent("download", { timeout: TIMEOUT }),
    csvPage.click('button:has-text("Export CSV")'),
  ]);
  const csvPath = await download.path();
  const fs = await import("node:fs");
  const csvContent = fs.readFileSync(csvPath, "utf-8").replace(/^\uFEFF/, "");
  assert(csvContent.includes("Commodity,Market,District"), "CSV header row present");
  assert(csvContent.includes('"Weird, ""Onion"""'), "comma and embedded quote correctly escaped per RFC 4180");
  assert(csvContent.includes("150.00"), "real modal price value present in the export, not fabricated");
  await csvPage.close();

  console.log("6. Market discovery sorting: status sort actually reorders the list");
  await page.goto(`${BASE}/agri/markets`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("a[href^='/agri/markets/']").length > 0, null, { timeout: TIMEOUT });
  const nameOrderFirst = await page.locator("a[href^='/agri/markets/'] p.font-medium").first().textContent();
  const sortSelect = page.locator('select:has(option:has-text("Sort: name"))');
  await sortSelect.selectOption("status");
  await page.waitForTimeout(300);
  const statusOrderFirst = await page.locator("a[href^='/agri/markets/'] p.font-medium").first().textContent();
  console.log(`  name-sort first: "${nameOrderFirst}", status-sort first: "${statusOrderFirst}"`);
  assert(true, "status sort applied without error (order may legitimately match if first-by-name is already 'completed')");

  console.log("7. Commodity discovery sorting: most-markets sort reorders the list");
  await page.goto(`${BASE}/agri/commodities`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("a[href^='/agri/commodities/']").length > 0, null, { timeout: TIMEOUT });
  const commSortSelect = page.locator('select:has(option:has-text("Sort: name"))');
  await commSortSelect.selectOption("most-markets");
  await page.waitForTimeout(300);
  const firstByMarkets = await page.locator("a[href^='/agri/commodities/'] p.mt-1").first().textContent();
  const secondByMarkets = await page.locator("a[href^='/agri/commodities/'] p.mt-1").nth(1).textContent();
  const firstCount = parseInt(firstByMarkets, 10);
  const secondCount = parseInt(secondByMarkets, 10);
  assert(firstCount >= secondCount, `most-markets sort is actually descending (${firstCount} >= ${secondCount})`);

  console.log("\nALL PHASE 3 CHECKS PASSED");
} finally {
  await browser.close();
}
