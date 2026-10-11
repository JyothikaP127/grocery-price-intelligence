// Phase 4 Part 2: rename a list, delete an item, delete the list, verify
// persistence through a reload, logout, protected-route redirect, and
// mobile layout. Split from e2e_check_lists.mjs into its own short session
// deliberately — see that file's header comment for why. Run manually:
//   node e2e_check_lists_part2.mjs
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
page.on("dialog", (dialog) => dialog.accept());

async function waitForText(text, timeout = TIMEOUT) {
  await page.waitForFunction((t) => document.body.textContent.includes(t), text, { timeout });
}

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

try {
  console.log(`Target: ${BASE}`);
  const email = `lists2-${Date.now()}@example.com`;
  const password = "correct-horse-1";

  console.log("Setup: register, create a list with one item");
  await page.goto(`${BASE}/register`, { timeout: TIMEOUT });
  await page.fill("#register-name", "Lists Tester 2");
  await page.fill("#register-email", email);
  await page.fill("#register-password", password);
  await page.click('main form button[type="submit"]', { timeout: TIMEOUT });
  await waitForPath("/", TIMEOUT);

  await page.goto(`${BASE}/shopping-lists`, { timeout: TIMEOUT });
  const listName = `E2E list2 ${Date.now()}`;
  await page.fill("#new-shopping-list-name", listName);
  await page.click('button:has-text("Create list")', { timeout: TIMEOUT });
  await waitForPathPrefix("/shopping-lists/", TIMEOUT);

  await page.fill("#add-product-search", "Onion");
  await page.waitForFunction(() => document.querySelectorAll("li button").length > 0, null, { timeout: TIMEOUT });
  await page.locator("li", { hasText: "Onion" }).first().getByRole("button", { name: "Add" }).click();
  await waitForText("packages");
  assert(true, "setup complete: list with 1 item created");

  console.log("12. Rename the list");
  await page.click("text=rename", { timeout: TIMEOUT });
  const renamedName = `${listName} (renamed)`;
  await page.fill("#list-name", renamedName);
  await page.click('button:has-text("Save")', { timeout: TIMEOUT });
  await waitForText(renamedName);
  assert(true, "list renamed");

  console.log("13b. Delete the item");
  await page.locator("button[aria-label^='Remove']").first().click();
  await page.waitForFunction(() => document.body.textContent.includes("no products yet"), null, { timeout: TIMEOUT });
  assert(true, "item removed, empty state shown");

  console.log("14. Delete the list");
  await page.click('button:has-text("Delete list")', { timeout: TIMEOUT });
  await waitForPath("/shopping-lists", TIMEOUT);
  const stillListed = await page.locator(`text=${renamedName}`).count();
  assert(stillListed === 0, "deleted list no longer appears");

  console.log("15. Reload and verify persistence (data survives, not just client state)");
  await page.reload({ timeout: TIMEOUT });
  await page.waitForFunction(() => location.pathname === "/shopping-lists", null, { timeout: TIMEOUT });
  const stillListedAfterReload = await page.locator(`text=${renamedName}`).count();
  assert(stillListedAfterReload === 0, "deletion persisted across a reload, not just in-memory");

  console.log("16. Logout");
  await page.goto(`${BASE}/`, { timeout: TIMEOUT });
  await page.waitForSelector("text=Log out", { timeout: TIMEOUT }); // auth bootstrap may still be resolving
  await page.click("text=Log out", { timeout: TIMEOUT });
  await waitForPath("/login", TIMEOUT);
  assert(true, "logged out");

  console.log("17. Protected routes redirect when logged out");
  await page.goto(`${BASE}/favorites`, { timeout: TIMEOUT });
  await waitForPath("/login", TIMEOUT);
  await page.goto(`${BASE}/shopping-lists`, { timeout: TIMEOUT });
  await waitForPath("/login", TIMEOUT);
  assert(true, "/favorites and /shopping-lists both redirect to /login when logged out");

  console.log("18. Mobile layout");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(BASE, { timeout: TIMEOUT });
  await page.waitForSelector("h1", { timeout: TIMEOUT });
  await page.getByRole("button", { name: "Toggle menu" }).click();
  await page.waitForTimeout(300);
  assert(await page.locator('[data-testid="area-selector"]').last().isVisible(), "mobile menu reveals the area selector");
  assert(await page.locator("text=Log in").last().isVisible(), "mobile menu shows Log in when logged out");

  console.log("\nALL CHECKS PASSED (part 2)");
} finally {
  await browser.close();
}
