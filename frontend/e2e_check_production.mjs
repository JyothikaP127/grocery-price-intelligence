// One-off Playwright script verifying the FULL flow against the real
// production deployment (not localhost). Run manually:
//   node e2e_check_production.mjs
// Render's free tier can cold-start a sleeping service on first request
// (can take 30-60s), so timeouts here are deliberately generous.
import { chromium } from "playwright";

const BASE = "https://grocery-price-intelligence.onrender.com";
const API = "https://grocery-price-intelligence-api.onrender.com";
const LONG = 60000;

function assert(condition, message) {
  if (!condition) throw new Error(`ASSERTION FAILED: ${message}`);
  console.log(`  OK: ${message}`);
}

const browser = await chromium.launch();
const page = await browser.newPage();
const areaSelect = () => page.locator('[data-testid="area-selector"]').first();
const searchInput = () => page.locator('[data-testid="product-search"]').first();

async function waitForProductsSettled(timeout = LONG) {
  await page.waitForFunction(
    () =>
      document.querySelectorAll("a[href^='/products/']").length > 0 ||
      document.body.textContent.includes("No products") ||
      document.body.textContent.includes("Unable to load"),
    null,
    { timeout },
  );
}

try {
  console.log(`Target: ${BASE}  (API: ${API})`);

  console.log("1. Homepage loads from production");
  await page.goto(BASE, { timeout: LONG });
  await page.waitForSelector("h1", { timeout: LONG });
  assert((await page.textContent("h1")).includes("Compare grocery prices"), "hero heading renders");
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="area-selector"] option').length > 1, null, {
    timeout: LONG,
  });
  assert(true, "area selector populated from the production /areas endpoint");

  console.log("2. Frontend is actually calling the production API (not localhost)");
  const apiRequests = [];
  page.on("request", (req) => {
    if (req.url().startsWith(API)) apiRequests.push(req.url());
  });
  await page.reload({ timeout: LONG });
  await page.waitForTimeout(3000);
  assert(apiRequests.length > 0, `observed ${apiRequests.length} requests to ${API}`);
  assert(
    apiRequests.every((u) => !u.includes("localhost")),
    "no requests to localhost from the production build",
  );

  console.log("3. Product search works");
  await searchInput().fill("rice");
  await page.getByRole("button", { name: "Search" }).first().click();
  await page.waitForURL(/\/products\?search=rice/, { timeout: LONG });
  await waitForProductsSettled();
  const searchCards = await page.locator("a[href^='/products/']").count();
  assert(searchCards > 0, `search for "rice" returned ${searchCards} result cards`);

  console.log("4. Category browsing works");
  await page.goto(`${BASE}/products`, { timeout: LONG });
  await page.waitForSelector("button[aria-pressed]", { timeout: LONG });
  await page.locator("button[aria-pressed]").filter({ hasText: "Grains" }).click();
  await page.waitForURL(/category_id=/, { timeout: LONG });
  await waitForProductsSettled();
  assert((await page.locator("a[href^='/products/']").count()) > 0, "Grains category shows products");

  console.log("5. Area selection works");
  await areaSelect().selectOption({ label: "Indiranagar" });
  await page.waitForTimeout(300);
  assert(
    (await page.evaluate(() => localStorage.getItem("grocery.selectedAreaId"))) !== null,
    "selected area persisted to localStorage",
  );

  console.log("6. Product details + price comparison + lowest price");
  await page.goto(`${BASE}/products?search=Sona+Masoori+Rice`, { timeout: LONG });
  await waitForProductsSettled();
  await page.locator("a[href^='/products/']").first().click();
  await page.waitForURL(/\/products\/\d+/, { timeout: LONG });
  await page.waitForSelector("table", { timeout: LONG });
  assert((await page.locator("text=Lowest price").count()) >= 1, "lowest price indicator shown");
  assert((await page.locator("text=curated demo data").count()) >= 1, "demo-data disclaimer present near prices");

  console.log("7. Price history chart loads");
  await page.click("text=View price history");
  await page.waitForURL(/\/price-history\/\d+/, { timeout: LONG });
  await page.waitForSelector('[role="img"] svg', { timeout: LONG });
  assert(true, "chart rendered in production");

  console.log("8. Registration works in production");
  const email = `prod-check-${Date.now()}@example.com`;
  await page.goto(`${BASE}/register`, { timeout: LONG });
  await page.fill("#register-name", "Production Check");
  await page.fill("#register-email", email);
  await page.fill("#register-password", "correct-horse-1");
  await page.click('main form button[type="submit"]');
  await page.waitForURL(BASE + "/", { timeout: LONG });
  assert(true, "register + auto-login redirected home");

  console.log("9. Session survives reload, profile loads");
  await page.reload({ timeout: LONG });
  await page.waitForTimeout(2000);
  await page.goto(`${BASE}/profile`, { timeout: LONG });
  await page.waitForSelector("dl", { timeout: LONG });
  assert((await page.textContent("dl")).includes(email), "profile shows the registered email after reload");

  console.log("10. Logout works, protected route redirects");
  await page.click("text=Log out");
  await page.waitForURL(`${BASE}/login`, { timeout: LONG });
  await page.goto(`${BASE}/profile`, { timeout: LONG });
  await page.waitForURL(`${BASE}/login`, { timeout: LONG });
  assert(true, "logged out and /profile redirects to /login");

  console.log("11. No access/refresh tokens in localStorage or sessionStorage");
  const ls = await page.evaluate(() => JSON.stringify(window.localStorage));
  const ss = await page.evaluate(() => JSON.stringify(window.sessionStorage));
  assert(!ls.toLowerCase().includes("token"), `localStorage clean: ${ls}`);
  assert(!ss.toLowerCase().includes("token"), `sessionStorage clean: ${ss}`);

  console.log("12. Mobile/responsive layout in production");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(BASE, { timeout: LONG });
  await page.waitForSelector("h1", { timeout: LONG });
  await page.getByRole("button", { name: "Toggle menu" }).click();
  await page.waitForTimeout(300);
  assert(await page.locator('[data-testid="area-selector"]').last().isVisible(), "mobile menu works in production");

  console.log("\nALL PRODUCTION CHECKS PASSED");
} finally {
  await browser.close();
}
