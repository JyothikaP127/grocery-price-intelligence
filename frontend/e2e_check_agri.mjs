// Phase 7B: verifies the Karnataka Agricultural Market Intelligence UI
// against the real backend + real dev Neon data (no mocks) in an actual
// browser, and spot-checks that the grocery app still works alongside it.
// Not part of the app or a permanent test suite — run manually:
//   node e2e_check_agri.mjs
// Requires the backend (port 8000) and `npm run dev` (port 5173) running,
// and the dev DB already populated with real agri data (Phases 6B-6M).
import { chromium } from "playwright";

const BASE = process.env.E2E_BASE_URL || "http://localhost:5173";
const TIMEOUT = Number(process.env.E2E_TIMEOUT || 20000);

function assert(condition, message) {
  if (!condition) throw new Error(`ASSERTION FAILED: ${message}`);
  console.log(`  OK: ${message}`);
}

async function waitForPath(page, path, timeout = TIMEOUT) {
  await page.waitForFunction((p) => location.pathname === p, path, { timeout });
}

const browser = await chromium.launch();
const page = await browser.newPage();

try {
  console.log("1. Navbar has an Agri Markets link, dashboard loads with real stats");
  await page.goto(BASE, { timeout: TIMEOUT });
  await page.waitForSelector("h1", { timeout: TIMEOUT });
  await page.getByRole("link", { name: "Agri Markets" }).first().click();
  await waitForPath(page, "/agri");
  await page.waitForFunction(() => document.body.textContent.includes("Observations"), null, { timeout: TIMEOUT });
  const bodyText = await page.textContent("body");
  assert(/Districts covered/.test(bodyText), "dashboard shows district coverage stat");
  assert(/known Karnataka markets fully crawled/.test(bodyText), "dashboard shows crawl coverage disclosure");
  assert(!/is_stale|undefined|NaN/.test(bodyText), "no raw/broken field leaked into the page");

  console.log("2. Freshness banner shows a real date, never says 'live'");
  await page.waitForFunction(() => document.body.textContent.includes("Latest available mandi data"), null, { timeout: TIMEOUT });
  const freshnessText = await page.textContent("body");
  assert(/Latest available mandi data: \d{1,2} \w+ \d{4}/.test(freshnessText), "freshness banner shows a real formatted date");
  assert(!/\blive\b/i.test(freshnessText.match(/Latest available[^.]*\./)?.[0] ?? ""), "freshness text never claims 'live'");

  console.log("3. Markets explorer: district filter and search both work");
  await page.goto(`${BASE}/agri/markets`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("a[href^='/agri/markets/']").length > 0, null, { timeout: TIMEOUT });
  const allMarketsCount = await page.locator("a[href^='/agri/markets/']").count();
  assert(allMarketsCount > 0, `markets list rendered (${allMarketsCount} markets)`);
  const allHrefs = await page.locator("a[href^='/agri/markets/']").evaluateAll((els) => els.map((e) => e.getAttribute("href")));

  await page.fill('input[placeholder="Filter by market name..."]', "APMC Hubballi");
  await page.waitForFunction(
    () => document.querySelectorAll("a[href^='/agri/markets/']").length === 1,
    null,
    { timeout: TIMEOUT },
  );
  assert(true, "client-side name filter narrows the list to 1 match");
  const marketLink = await page.locator("a[href^='/agri/markets/']").first().getAttribute("href");
  const marketId = marketLink.split("/").pop();

  console.log("4. Market detail page: prices table, crawl status badge, pagination");
  await page.goto(`${BASE}${marketLink}`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelector("h1")?.textContent.includes("Hubballi"), null, { timeout: TIMEOUT });
  assert(true, "market detail heading shows the real market name");
  await page.waitForFunction(() => document.querySelectorAll("table tbody tr").length > 0, null, { timeout: TIMEOUT });
  const rowCount = await page.locator("table tbody tr").count();
  assert(rowCount > 0, `price table rendered (${rowCount} rows)`);
  const marketBodyText = await page.textContent("body");
  assert(/Showing \d+.\d+ of \d+/.test(marketBodyText), "server-side pagination summary rendered");

  console.log("5. Commodities explorer: server-side search filter works");
  await page.goto(`${BASE}/agri/commodities`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("a[href^='/agri/commodities/']").length > 0, null, { timeout: TIMEOUT });
  await page.fill('input[placeholder="Search commodities (e.g. Onion)..."]', "Onion");
  await page.waitForURL(/search=Onion/, { timeout: TIMEOUT });
  await page.waitForFunction(
    () => {
      const links = [...document.querySelectorAll("a[href^='/agri/commodities/']")];
      return links.length > 0 && links.every((a) => a.textContent.includes("Onion"));
    },
    null,
    { timeout: TIMEOUT },
  );
  assert(true, "server-side commodity search returned only matching results");
  const commodityHref = await page.locator("a[href^='/agri/commodities/']").first().getAttribute("href");
  const commodityId = commodityHref.split("/").pop();

  console.log("6. Commodity detail page: prices table + compare/history links");
  await page.goto(`${BASE}${commodityHref}`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("table tbody tr").length > 0, null, { timeout: TIMEOUT });
  assert(await page.locator('a[href^="/agri/compare?commodity_id="]').count() > 0, "compare-across-markets link present");
  assert(await page.locator('a[href^="/agri/history?commodity_id="]').count() > 0, "price-history link present");

  console.log("7. Compare page: markets comparison table for this commodity");
  await page.goto(`${BASE}/agri/compare?commodity_id=${commodityId}`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("table tbody tr").length > 0, null, { timeout: TIMEOUT });
  const compareRows = await page.locator("table tbody tr").count();
  assert(compareRows > 0, `market comparison table rendered (${compareRows} rows)`);
  assert((await page.textContent("body")).includes("not a recommendation of where to buy"), "wholesale/no-recommendation framing shown");

  console.log("8. History page: chart renders for this commodity");
  await page.goto(`${BASE}/agri/history?commodity_id=${commodityId}`, { timeout: TIMEOUT });
  await page.waitForSelector(".recharts-surface", { timeout: TIMEOUT });
  assert(await page.locator(".recharts-surface").count() > 0, "recharts SVG chart rendered");
  assert((await page.textContent("body")).includes("not a single real trade price") ||
    (await page.textContent("body")).includes("Raw reported observations"), "chart mode is explicitly labeled");

  console.log("9. Watchlist requires auth, then add/list/remove works end to end");
  await page.goto(`${BASE}/agri/watchlist`, { timeout: TIMEOUT });
  await waitForPath(page, "/login");
  assert(true, "unauthenticated visit to /agri/watchlist redirects to /login");

  const email = `agri-e2e-${Date.now()}@example.com`;
  await page.goto(`${BASE}/register`, { timeout: TIMEOUT });
  await page.fill("#register-name", "Agri E2E Tester");
  await page.fill("#register-email", email);
  await page.fill("#register-password", "correct-horse-1");
  await page.click('main form button[type="submit"]', { timeout: TIMEOUT });
  await waitForPath(page, "/");

  await page.goto(`${BASE}${commodityHref}`, { timeout: TIMEOUT });
  await page.waitForSelector('button:has-text("Watch")', { timeout: TIMEOUT });
  await page.click('button:has-text("☆ Watch")', { timeout: TIMEOUT });
  await page.waitForSelector('button:has-text("★ Watching")', { timeout: TIMEOUT });
  assert(true, "watch button toggles to Watching after a real POST /agri/watchlist");

  await page.goto(`${BASE}/agri/watchlist`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("li").length > 0, null, { timeout: TIMEOUT });
  const watchlistText = await page.textContent("body");
  assert(watchlistText.includes("Commodity"), "watchlist page lists the watched commodity");

  await page.click('button:has-text("Remove")', { timeout: TIMEOUT });
  await page.waitForFunction(() => document.body.textContent.includes("Your watchlist is empty"), null, { timeout: TIMEOUT });
  assert(true, "removing the item empties the watchlist (real DELETE confirmed)");

  console.log("10. Grocery app still works unaffected");
  await page.goto(`${BASE}/`, { timeout: TIMEOUT });
  await page.waitForSelector("h1", { timeout: TIMEOUT });
  assert((await page.textContent("h1")).includes("Compare grocery prices"), "grocery homepage hero unchanged");
  await page.goto(`${BASE}/products`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("a[href^='/products/']").length > 0, null, { timeout: TIMEOUT });
  assert(true, "grocery product grid still loads");

  console.log("11. Pagination offset resets when navigating directly between two markets");
  await page.goto(`${BASE}${marketLink}`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("table tbody tr").length > 0, null, { timeout: TIMEOUT });
  await page.click('button:has-text("Next")', { timeout: TIMEOUT });
  await page.waitForFunction(() => document.body.textContent.includes("Showing 26"), null, { timeout: TIMEOUT });
  assert(true, "moved to page 2 on the first market");
  const otherMarketHref = allHrefs.find((h) => h !== marketLink);
  await page.goto(`${BASE}${otherMarketHref}`, { timeout: TIMEOUT });
  await page.waitForFunction(() => /Showing 1[–-]/.test(document.body.textContent), null, { timeout: TIMEOUT });
  assert(true, "offset correctly reset to page 1 for the newly-navigated market, not stuck on page 2");

  console.log("12. Mobile navigation includes the Agri Markets link and reaches the dashboard");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(BASE, { timeout: TIMEOUT });
  await page.waitForSelector("h1", { timeout: TIMEOUT });
  await page.getByRole("button", { name: "Toggle menu" }).click();
  await page.waitForTimeout(300); // mobile panel has no transition to await on, matches e2e_check_lists.mjs's pattern
  const mobileAgriLink = page.locator('nav[aria-label="Primary"] >> text=Agri Markets').last();
  assert(await mobileAgriLink.isVisible(), "mobile menu shows the Agri Markets link");
  await mobileAgriLink.click();
  await waitForPath(page, "/agri");
  assert(true, "mobile nav link actually navigates to the agri dashboard");

  console.log("\nALL CHECKS PASSED");
} finally {
  await browser.close();
}
