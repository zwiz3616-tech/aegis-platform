import { test, expect } from "@playwright/test";

// Reuses the shared authenticated state from global-setup.ts (see
// playwright.config.ts) instead of logging in per test, both for speed and
// to avoid tripping the /auth/login rate limiter.

const PRIMARY_PAGES: { href: string; heading: string }[] = [
  { href: "/executive", heading: "Executive Command Centre" },
  { href: "/intelligence", heading: "AEGIS Intelligence" },
  { href: "/finance", heading: "Financial Intelligence" },
  { href: "/operations", heading: "Operations Intelligence" },
  { href: "/knowledge", heading: "Corporate Knowledge" },
  { href: "/agents", heading: "AI Agent Studio" },
  { href: "/workflows", heading: "Workflow Automation" },
  { href: "/risk", heading: "Risk and Compliance" },
  { href: "/reports", heading: "Reports and Analytics" },
  { href: "/governance", heading: "AI Governance" },
  { href: "/admin/organization", heading: "Organization" },
  { href: "/admin/users", heading: "User Management" },
  { href: "/admin/integrations", heading: "Integrations" },
];

test("every primary nav item opens a functioning page", async ({ page }) => {
  for (const { href, heading } of PRIMARY_PAGES) {
    await page.goto(href);
    await expect(page.getByRole("heading", { name: heading })).toBeVisible();
    // a 500/unhandled error would render the app's own error boundary, not the heading
    await expect(page.getByText(/application error/i)).toHaveCount(0);
  }
});

test("AI Agent Studio lists the two seeded example agents", async ({ page }) => {
  await page.goto("/agents");
  await expect(page.getByText("Executive Research Analyst")).toBeVisible();
  await expect(page.getByText("Financial Analysis Agent")).toBeVisible();
});

test("risk register shows the seeded demo risk", async ({ page }) => {
  await page.goto("/risk");
  await expect(page.getByText("Key vendor concentration risk")).toBeVisible();
});

test("AEGIS Intelligence chat surfaces a real error instead of a fabricated answer when no API key is configured", async ({
  page,
}) => {
  await page.goto("/intelligence");
  await page.getByPlaceholder("Ask AEGIS Intelligence…").fill("What is our revenue?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/could not respond|ANTHROPIC_API_KEY/i)).toBeVisible({ timeout: 15000 });
});
