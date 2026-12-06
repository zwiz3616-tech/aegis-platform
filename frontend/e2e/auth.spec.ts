import { test, expect } from "@playwright/test";

const DEMO_EMAIL = "admin@aegis-demo.com";
const DEMO_PASSWORD = "DemoPass123!";

// These tests exercise the login/logout flow itself, so they intentionally
// start with no stored session (unlike navigation.spec.ts, which reuses the
// shared authenticated state from global-setup.ts for speed and to avoid
// tripping the /auth/login rate limiter — see SECURITY_DESIGN.md §5).
test.use({ storageState: { cookies: [], origins: [] } });

test("login with demo account reaches the executive dashboard with real data", async ({ page }) => {
  await page.goto("/login");
  await page.getByPlaceholder("you@company.com").fill(DEMO_EMAIL);
  await page.getByPlaceholder("••••••••").fill(DEMO_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/executive$/);
  await expect(page.getByText("Revenue (90d)")).toBeVisible();
  // seeded demo org data is marked is_demo_data and must be badged as such
  await expect(page.getByText(/Synthetic demo data/i)).toBeVisible();
});

test("wrong password is rejected with a visible error, not a silent failure", async ({ page }) => {
  await page.goto("/login");
  await page.getByPlaceholder("you@company.com").fill(DEMO_EMAIL);
  await page.getByPlaceholder("••••••••").fill("WrongPassword!");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByText(/invalid/i)).toBeVisible();
});

test("an unauthenticated visit to a protected page redirects to login", async ({ page }) => {
  await page.goto("/executive");
  await expect(page).toHaveURL(/\/login$/);
});

test("logout clears the session and returns to login", async ({ page }) => {
  await page.goto("/login");
  await page.getByPlaceholder("you@company.com").fill(DEMO_EMAIL);
  await page.getByPlaceholder("••••••••").fill(DEMO_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/executive$/);

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login$/);

  await page.goto("/executive");
  await expect(page).toHaveURL(/\/login$/);
});
