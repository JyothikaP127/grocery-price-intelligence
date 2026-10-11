// One-off Playwright script verifying the Phase 3 browse/compare/history
// flow (and that Phase 2 auth still works alongside it) in a real browser.
// Not part of the app or a permanent test suite — run manually:
//   node e2e_check_browse.mjs
// Requires the backend (port 8000) and `npm run dev` (port 5173) running.
import { chromium } from "playwright";

const BASE = "http://localhost:5173";

function assert(condition, message) {
  if (!condition) throw new Error(`ASSERTION FAILED: ${message}`);
  console.log(`  OK: ${message}`);
}

const browser = await chromium.launch();
const page = await browser.newPage();
const areaSelect = () => page.locator('[data-testid="area-selector"]').first();
const searchInput = () => page.locator('[data-testid="product-search"]').first();

// Waits for either product cards or an empty/error state to settle, rather
// than a fixed sleep — the Neon free-tier dev DB has variable cold-connection
// latency (seen in Phase 2 too), so a short fixed wait is flaky, not wrong.
async function waitForProductsSettled(timeout = 15000) {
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
  console.log("1. Homepage loads");
  await page.goto(BASE, { timeout: 20000 });
  await page.waitForSelector("h1", { timeout: 20000 });
  assert((await page.textContent("h1")).includes("Compare grocery prices"), "hero heading renders");
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="area-selector"] option').length > 1, null, { timeout: 20000 });
  assert(true, "area selector populated from /areas");

  console.log("2. Product search works");
  await searchInput().fill("rice");
  await page.getByRole("button", { name: "Search" }).first().click();
  await page.waitForURL(/\/products\?search=rice/, { timeout: 20000 });
  await page.waitForSelector("text=Browse groceries", { timeout: 20000 });
  await waitForProductsSettled();
  const searchCards = await page.locator("a[href^='/products/']").count();
  assert(searchCards > 0, `search for "rice" returned ${searchCards} result cards`);

  console.log("3. Category browsing works");
  await page.goto(`${BASE}/products`, { timeout: 20000 });
  await page.waitForSelector("button[aria-pressed]", { timeout: 20000 });
  const categoryButtons = page.locator("button[aria-pressed]");
  const grainsButton = categoryButtons.filter({ hasText: "Grains" });
  await grainsButton.click();
  await page.waitForURL(/category_id=/, { timeout: 20000 });
  await waitForProductsSettled();
  const categoryCards = await page.locator("a[href^='/products/']").count();
  assert(categoryCards > 0, `Grains category shows ${categoryCards} products`);

  console.log("4. Area selection works and persists");
  const areaOptions = await areaSelect().locator("option").allTextContents();
  assert(areaOptions.some((name) => name.trim() === "Indiranagar"), "Indiranagar is one of the seeded areas");
  await areaSelect().selectOption({ label: "Indiranagar" });
  await page.waitForTimeout(200);
  const storedAreaId = await page.evaluate(() => localStorage.getItem("grocery.selectedAreaId"));
  assert(Boolean(storedAreaId), `selected area persisted to localStorage (id=${storedAreaId})`);

  console.log("5. Product details work");
  await page.goto(`${BASE}/products?search=Sona+Masoori+Rice`, { timeout: 20000 });
  await waitForProductsSettled();
  await page.locator("a[href^='/products/']").first().click();
  await page.waitForURL(/\/products\/\d+/, { timeout: 20000 });
  await page.waitForSelector("h1", { timeout: 20000 });
  const productTitle = await page.textContent("h1");
  assert(productTitle.length > 0, `product details page shows "${productTitle}"`);

  console.log("6 & 7. Price comparison works, lowest price displayed");
  await page.waitForSelector("table", { timeout: 20000 });
  const lowestBadgeCount = await page.locator("text=Lowest price").count();
  assert(lowestBadgeCount >= 1, "a 'Lowest price' indicator is shown");

  console.log("8. Price history chart loads");
  await page.click("text=View price history");
  await page.waitForURL(/\/price-history\/\d+/, { timeout: 20000 });
  await page.waitForSelector('[role="img"]', { timeout: 20000 });
  const svgCount = await page.locator('[role="img"] svg').count();
  assert(svgCount > 0, "chart SVG rendered");

  console.log("9. No-price state");
  // product_id=14 (Masoor Dal) / Whitefield is a confirmed zero-coverage
  // combination in the current deterministic seed (verified directly
  // against the DB), so this is a real assertion, not a best-effort probe.
  await page.goto(`${BASE}/products/14`, { timeout: 20000 });
  await page.waitForSelector("h1", { timeout: 20000 });
  await areaSelect().selectOption({ label: "Whitefield" });
  await page.waitForFunction(() => document.body.textContent.includes("No price data is available"), null, {
    timeout: 15000,
  });
  assert(true, "no-price empty state renders correctly for a known zero-coverage product/area combo");

  console.log("10. Invalid product shows a clean not-found state");
  await page.goto(`${BASE}/products/999999999`, { timeout: 20000 });
  await page.waitForFunction(() => document.body.textContent.toLowerCase().includes("not found"), null, {
    timeout: 20000,
  });
  assert(true, "invalid product id shows a 'not found' message, not a crash");

  console.log("11 & 12. Login and logout still work");
  const email = `phase3-${Date.now()}@example.com`;
  await page.goto(`${BASE}/register`, { timeout: 20000 });
  await page.fill("#register-name", "Phase Three");
  await page.fill("#register-email", email);
  await page.fill("#register-password", "correct-horse-1");
  await page.click('main form button[type="submit"]'); // scoped: Navbar also has a (search) form/submit button
  await page.waitForURL(`${BASE}/`, { timeout: 20000 });
  assert(true, "register + auto-login redirected home");

  console.log("13. Session survives a page reload");
  await page.reload();
  await page.waitForTimeout(1500);
  await page.goto(`${BASE}/profile`, { timeout: 20000 });
  await page.waitForSelector("dl", { timeout: 20000 });
  assert((await page.textContent("dl")).includes(email), "still authenticated after reload — profile loads");

  console.log("14. Protected profile page works, then logout");
  await page.click("text=Log out");
  await page.waitForURL(`${BASE}/login`, { timeout: 20000 });
  await page.goto(`${BASE}/profile`, { timeout: 20000 });
  await page.waitForURL(`${BASE}/login`, { timeout: 20000 });
  assert(true, "logged out, and /profile now redirects to /login");

  console.log("15. Mobile/responsive layout");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(BASE, { timeout: 20000 });
  await page.waitForSelector("h1", { timeout: 20000 });
  const desktopNavSearchVisible = await page
    .locator("header > div > div.hidden.md\\:block")
    .first()
    .isVisible()
    .catch(() => false);
  assert(!desktopNavSearchVisible, "desktop nav search is hidden at mobile width");
  const menuButton = page.getByRole("button", { name: "Toggle menu" });
  await menuButton.click();
  await page.waitForTimeout(200);
  // The mobile menu's AreaSelector is a second instance that only exists in
  // the DOM once the menu is open, rendered after the (always-hidden-at-this-
  // width) desktop one — .last() targets the one that's actually visible now.
  const mobileAreaSelectorVisible = await page.locator('[data-testid="area-selector"]').last().isVisible();
  assert(mobileAreaSelectorVisible, "mobile menu reveals the area selector");

  console.log("\nALL CHECKS PASSED");
} finally {
  await browser.close();
}
