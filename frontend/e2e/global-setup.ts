import { chromium, type FullConfig } from "@playwright/test";

const DEMO_EMAIL = "admin@aegis-demo.com";
const DEMO_PASSWORD = "DemoPass123!";

export default async function globalSetup(config: FullConfig) {
  const baseURL = config.projects[0]?.use.baseURL ?? "http://localhost:3000";
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(`${baseURL}/login`);
  await page.getByPlaceholder("you@company.com").fill(DEMO_EMAIL);
  await page.getByPlaceholder("••••••••").fill(DEMO_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/executive$/);
  await page.context().storageState({ path: "e2e/.auth/demo-admin.json" });
  await browser.close();
}
