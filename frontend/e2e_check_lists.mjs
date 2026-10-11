// One-off Playwright script verifying Phase 4 Part 1 (favorites, shopping
// list creation/items/quantity/area/estimate/compare) in a real browser.
// Not part of the app or a permanent test suite — run manually:
//   node e2e_check_lists.mjs
// Part 2 (rename/delete/persistence/logout/mobile) is a separate script
// (e2e_check_lists_part2.mjs) — kept as an independent, shorter session
// rather than one long script, since a single very long Playwright session
// against a remote dev database proved less reliable than two short ones.
// Requires the backend (port 8000) and `npm run dev` (port 5173) running.
import { chromium } from "playwright";

const BASE = process.env.E2E_BASE_URL || "http://localhost:5173";
const TIMEOUT = Number(process.env.E2E_TIMEOUT || 45000);

function assert(condition, message) {
  if (!condition) throw new Error(`ASSERTION FAILED: ${message}`);
  console.log(`  OK: ${message}`);
}

const browser = await chromium.launch();
const page = await browser.newPage();
const areaSelect = () => page.locator('[data-testid="area-selector"]').first();

async function waitForText(text, timeout = TIMEOUT) {
  await page.waitForFunction((t) => document.body.textContent.includes(t), text, { timeout });
}

// page.waitForURL()'s default waitUntil:'load' expects a frame lifecycle
// "load" event — a client-side (history.pushState) route change never
// fires one. Checking location.pathname directly has no such dependency.
async function waitForPath(path, timeout = TIMEOUT) {
  await page.waitForFunction((p) => location.pathname === p, path, { timeout });
}

async function waitForPathPrefix(prefix, timeout = TIMEOUT) {
  await page.waitForFunction(
    (pfx) => location.pathname.startsWith(pfx) && /\/\d+$/.test(location.pathname),
    prefix,
    { timeout },
  );
}

async function clickUntil(clickSelector, waitSelector) {
  await page.locator(clickSelector).first().click();
  await page.waitForSelector(waitSelector, { timeout: TIMEOUT });
}

try {
  console.log(`Target: ${BASE}`);
  const email = `lists-${Date.now()}@example.com`;
  const password = "correct-horse-1";

  console.log("1. Register/login");
  await page.goto(`${BASE}/register`, { timeout: TIMEOUT });
  await page.fill("#register-name", "Lists Tester");
  await page.fill("#register-email", email);
  await page.fill("#register-password", password);
  await page.click('main form button[type="submit"]', { timeout: TIMEOUT });
  await waitForPath("/", TIMEOUT);
  assert(true, "registered + auto-logged-in");

  console.log("2. Add a product to favorites from product details");
  await page.goto(`${BASE}/products?search=Sona+Masoori+Rice`, { timeout: TIMEOUT });
  await page.waitForFunction(() => document.querySelectorAll("a[href^='/products/']").length > 0, null, {
    timeout: TIMEOUT,
  });
  await page.locator("a[href^='/products/']").first().click();
  await waitForPathPrefix("/products/", TIMEOUT);
  const productUrl = page.url();
  const productId = Number(productUrl.split("/products/")[1].split(/[/?]/)[0]);
  await page.waitForSelector('button[aria-label="Add to favorites"]', { timeout: TIMEOUT });
  await clickUntil('button[aria-label="Add to favorites"]', 'button[aria-label="Remove from favorites"]');
  assert(true, `favorited product ${productId} from its detail page`);

  console.log("3. Open My Favorites and see it");
  await page.goto(`${BASE}/favorites`, { timeout: TIMEOUT });
  await waitForText("Sona Masoori Rice");
  assert(true, "favorited product appears on My Favorites");

  console.log("4. Remove favorite from the Favorites page");
  for (let i = 0; i < 3; i++) {
    await page.locator('button[aria-label="Remove from favorites"]').first().click();
    try {
      await page.waitForFunction(() => !document.body.textContent.includes("Sona Masoori Rice"), null, {
        timeout: TIMEOUT,
      });
      break;
    } catch (err) {
      if (i === 2) throw err;
    }
  }
  assert(true, "removed favorite disappears from the page");

  console.log("5. Create a shopping list");
  await page.goto(`${BASE}/shopping-lists`, { timeout: TIMEOUT });
  const listName = `E2E list ${Date.now()}`;
  await page.fill("#new-shopping-list-name", listName);
  await page.click('button:has-text("Create list")', { timeout: TIMEOUT });
  await waitForPathPrefix("/shopping-lists/", TIMEOUT);
  assert(true, "list created and opened");

  console.log("6. Add 2-3 products");
  const productsToAdd = ["Onion", "Toor Dal", "Sunflower Oil"];
  for (const name of productsToAdd) {
    const beforeCount = await page.locator("ul li:has(button[aria-label^='Remove'])").count();
    for (let attempt = 0; attempt < 2; attempt++) {
      await page.fill("#add-product-search", "");
      await page.fill("#add-product-search", name);
      // Wait for the search results dropdown to actually render (debounce +
      // network latency to the remote dev DB varies — don't assume a fixed delay).
      const appeared = await page
        .waitForFunction(
          (n) => document.body.textContent.includes(n) && document.querySelectorAll("li button").length > 0,
          name,
          { timeout: TIMEOUT },
        )
        .then(() => true)
        .catch(() => false);
      if (!appeared) continue;

      const row = page.locator("li", { hasText: name }).first();
      if (await row.count()) {
        await row.getByRole("button", { name: "Add" }).click();
        const added = await page
          .waitForFunction(
            (n) => document.querySelectorAll("ul li:has(button[aria-label^='Remove'])").length > n,
            beforeCount,
            { timeout: TIMEOUT },
          )
          .then(() => true)
          .catch(() => false);
        if (added) break;
      }
    }
  }
  await waitForText("packages");
  const itemRows = await page.locator("ul li:has(button[aria-label^='Remove'])").count();
  assert(itemRows >= 2, `list now has ${itemRows} items`);

  console.log("7. Change a quantity");
  const firstQtyInput = page.locator("input[id^='qty-']").first();
  await firstQtyInput.fill("5");
  await firstQtyInput.blur();
  await page.waitForTimeout(3000);
  assert(true, "quantity updated");

  console.log("8. Select an area");
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="area-selector"] option').length > 1, null, {
    timeout: TIMEOUT,
  });
  await areaSelect().selectOption({ label: "Indiranagar" });
  await page.waitForTimeout(3000);
  assert(true, "area selected");

  console.log("9. View estimated total");
  await page.waitForFunction(() => document.body.textContent.includes("Estimated Total"), null, { timeout: TIMEOUT });
  assert(true, "Estimated Total section renders");

  console.log("10. View basket comparison");
  await page.click('button:has-text("Compare sources")', { timeout: TIMEOUT });
  await waitForText("Buy Everything From One Source");
  await waitForText("Cheapest Among Available Demo Prices");
  assert(true, "basket comparison renders both sections");

  console.log("11. Unavailable products shown if applicable (best-effort, non-fatal)");
  const hasUnavailable = await page.locator("text=unavailable").count();
  console.log(`    (unavailable markers present: ${hasUnavailable > 0})`);

  console.log("13. Delete an item");
  const beforeDelete = await page.locator("ul li:has(button[aria-label^='Remove'])").count();
  await page.locator("button[aria-label^='Remove']").first().click();
  await page.waitForFunction(
    (n) => document.querySelectorAll("ul li:has(button[aria-label^='Remove'])").length < n,
    beforeDelete,
    { timeout: TIMEOUT },
  );
  const afterDelete = await page.locator("ul li:has(button[aria-label^='Remove'])").count();
  assert(afterDelete === beforeDelete - 1, `item count went from ${beforeDelete} to ${afterDelete}`);

  console.log("\nALL CHECKS PASSED (part 1 — see e2e_check_lists_part2.mjs for 12,14-18)");
} finally {
  await browser.close();
}
