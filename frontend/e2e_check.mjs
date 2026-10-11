// One-off Playwright script to verify the Phase 2 auth flow in a real
// browser. Not part of the app or a permanent test suite — run manually:
//   node e2e_check.mjs
// Requires the backend (port 8000) and `npm run dev` (port 5173) running.
import { chromium } from "playwright";

const BASE = "http://localhost:5173";
const email = `e2e-${Date.now()}@example.com`;
const password = "correct-horse-1";
const fullName = "E2E Test User";

function assert(condition, message) {
  if (!condition) throw new Error(`ASSERTION FAILED: ${message}`);
  console.log(`  OK: ${message}`);
}

const browser = await chromium.launch();
const page = await browser.newPage();

try {
  console.log("1. Register");
  await page.goto(`${BASE}/register`);
  await page.fill('input[type="text"]', fullName);
  await page.fill('input[type="email"]', email);
  await page.fill('input[type="password"]', password);
  await page.click('main form button[type="submit"]');
  await page.waitForURL(`${BASE}/`, { timeout: 20000 });
  assert(true, "register + auto-login redirected to /");
  assert((await page.textContent("header")).includes(fullName), "navbar shows the registered user's name");

  console.log("2. No tokens in localStorage/sessionStorage");
  const localStorageDump = await page.evaluate(() => JSON.stringify(window.localStorage));
  const sessionStorageDump = await page.evaluate(() => JSON.stringify(window.sessionStorage));
  assert(!localStorageDump.includes("access_token"), "localStorage has no access_token");
  assert(!localStorageDump.toLowerCase().includes("token"), `localStorage is clean: ${localStorageDump}`);
  assert(!sessionStorageDump.toLowerCase().includes("token"), `sessionStorage is clean: ${sessionStorageDump}`);

  console.log("3. Refresh cookie is not readable via document.cookie (httpOnly)");
  const jsCookies = await page.evaluate(() => document.cookie);
  assert(!jsCookies.includes("refresh_token"), `document.cookie hides the httpOnly cookie: "${jsCookies}"`);

  console.log("4. Refresh cookie DOES exist in the browser's cookie jar (set by the server)");
  const cookies = await page.context().cookies();
  const refreshCookie = cookies.find((c) => c.name === "refresh_token");
  assert(Boolean(refreshCookie), "refresh_token cookie is present in the cookie jar");
  assert(refreshCookie.httpOnly === true, "refresh_token cookie has httpOnly=true");

  console.log("5. Authenticated state survives a page reload (silent refresh)");
  await page.reload();
  await page.waitForSelector("header", { timeout: 20000 });
  await page.waitForFunction((name) => document.querySelector("header").textContent.includes(name), fullName, {
    timeout: 20000,
  });
  assert(true, "still authenticated after reload, via /auth/refresh");
  assert(page.url() === `${BASE}/`, "did not get bounced to /login on reload");

  console.log("6. Profile page shows correct data");
  await page.goto(`${BASE}/profile`);
  await page.waitForSelector("dl");
  const profileText = await page.textContent("dl");
  assert(profileText.includes(email), "profile page shows the registered email");

  console.log("7. Logout");
  await page.click("text=Log out");
  await page.waitForURL(`${BASE}/login`, { timeout: 20000 });
  assert(true, "logout redirected to /login");

  const cookiesAfterLogout = await page.context().cookies();
  const refreshCookieAfterLogout = cookiesAfterLogout.find((c) => c.name === "refresh_token");
  assert(!refreshCookieAfterLogout || refreshCookieAfterLogout.value === "", "refresh cookie cleared after logout");

  console.log("8. Protected route redirects when logged out");
  // "/" is intentionally public as of Phase 3 (guest browsing) — "/profile"
  // is the route that's still actually behind ProtectedRoute.
  await page.goto(`${BASE}/profile`);
  await page.waitForURL(`${BASE}/login`, { timeout: 20000 });
  assert(true, "visiting /profile while logged out redirects to /login");

  console.log("9. Wrong password shows an error and does not navigate");
  await page.fill('input[type="email"]', email);
  await page.fill('input[type="password"]', "totally-wrong-password");
  await page.click('main form button[type="submit"]');
  await page.waitForSelector("p.text-red-600", { timeout: 20000 });
  assert(page.url() === `${BASE}/login`, "stayed on /login after a failed attempt");
  const errorText = await page.textContent("p.text-red-600");
  assert(Boolean(errorText), `error message shown: "${errorText}"`);

  console.log("10. Correct login works again");
  await page.fill('input[type="password"]', password);
  await page.click('main form button[type="submit"]');
  // Redirects to /profile, not /: the login page preserves location.state.from
  // from step 8's redirect-with-state, which is the correct "return to where
  // you were going" behavior, not a bug.
  await page.waitForURL(`${BASE}/profile`, { timeout: 20000 });
  assert(true, "re-login succeeded and returned to the originally-requested page");

  console.log("\nALL CHECKS PASSED");
} finally {
  await browser.close();
}
