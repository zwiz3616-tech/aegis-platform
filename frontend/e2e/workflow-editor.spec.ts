import { test, expect, type Page } from "@playwright/test";

// Reuses the shared authenticated state from global-setup.ts.

async function dragHandle(page: Page, fromNodeText: string, fromHandle: "bottom", toNodeText: string, toHandle: "top") {
  const fromNode = page.locator(".react-flow__node", { hasText: fromNodeText });
  const toNode = page.locator(".react-flow__node", { hasText: toNodeText });
  const fromHandleLocator = fromNode.locator(`[data-handlepos="${fromHandle}"]`);
  const toHandleLocator = toNode.locator(`[data-handlepos="${toHandle}"]`);

  const fromBox = (await fromHandleLocator.boundingBox())!;
  const toBox = (await toHandleLocator.boundingBox())!;
  const startX = fromBox.x + fromBox.width / 2;
  const startY = fromBox.y + fromBox.height / 2;
  const endX = toBox.x + toBox.width / 2;
  const endY = toBox.y + toBox.height / 2;

  await page.mouse.move(startX, startY);
  await page.mouse.down();
  // dispatch several intermediate moves: react-flow's connection-tracking
  // polls handle proximity on each pointermove to find the drop target
  const steps = 10;
  for (let i = 1; i <= steps; i++) {
    await page.mouse.move(startX + ((endX - startX) * i) / steps, startY + ((endY - startY) * i) / steps);
    await page.waitForTimeout(20);
  }
  await page.waitForTimeout(100);
  await page.mouse.up();
}

test("create, wire, save, activate and run a workflow with an approval gate", async ({ page }) => {
  await page.goto("/workflows/new");

  await page.locator("input").first().fill("E2E Vendor Approval");

  // Add Approval and Notification steps alongside the default Trigger node.
  await page.getByText("Add step").locator("..").getByRole("button", { name: "Approval", exact: true }).click();
  await page.getByText("Add step").locator("..").getByRole("button", { name: "Notification", exact: true }).click();
  // newly added nodes can render outside the viewport react-flow fit on initial
  // mount (fitView only fits once, at mount) - re-fit so all three are visible
  await page.getByRole("button", { name: "fit view" }).click();
  await page.waitForTimeout(500);

  await dragHandle(page, "Trigger", "bottom", "Approval", "top");
  await dragHandle(page, "Approval", "bottom", "Notification", "top");
  await expect(page.locator(".react-flow__edge")).toHaveCount(2);

  // Fill in the approval reason and notification message (fields have no
  // htmlFor/id association, so target the single visible config input).
  await page.locator(".react-flow__node", { hasText: "Approval" }).click();
  await page.locator("input").last().fill("E2E test: vendor contract requires sign-off.");
  await page.locator("input").last().blur();
  await page.locator(".react-flow__node", { hasText: "Notification" }).click();
  await page.locator("input").last().fill("E2E test: approval decision recorded.");
  await page.locator("input").last().blur();

  await page.getByRole("button", { name: "Save workflow" }).click();

  await expect(page).toHaveURL(/\/workflows\/[0-9a-f-]+$/, { timeout: 10000 });
  await expect(page.getByText("E2E Vendor Approval")).toBeVisible();

  // The saved definition should round-trip through the editor with all three nodes and edges connecting them.
  await expect(page.locator(".react-flow__node", { hasText: "Trigger" })).toBeVisible();
  await expect(page.locator(".react-flow__node", { hasText: "Approval" })).toBeVisible();
  await expect(page.locator(".react-flow__node", { hasText: "Notification" })).toBeVisible();
  // the editor strips the synthetic __start__->trigger edge from display, so only
  // the two user-drawn edges (trigger->approval, approval->notification) render
  await expect(page.locator(".react-flow__edge")).toHaveCount(2);

  await page.getByRole("button", { name: "Activate" }).click();
  await expect(page.getByText("active")).toBeVisible();

  await page.getByRole("button", { name: "Run now" }).click();
  await expect(page.getByText(/\(trigger\) — ok/)).toBeVisible({ timeout: 10000 });
  await expect(page.getByText(/approval_\w+ \(approval\) — pending_approval/)).toBeVisible();
  await expect(page.getByText("paused")).toBeVisible();
});
