import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("home page renders TracePanel and passes axe accessibility scan", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Offer Inbox Guard" })).toBeVisible();
  await expect(page.getByRole("complementary", { name: "Agent trace" })).toBeVisible();

  const results = await new AxeBuilder({ page }).analyze();
  const seriousOrCritical = results.violations.filter(
    (v) => v.impact === "serious" || v.impact === "critical",
  );
  expect(seriousOrCritical).toEqual([]);
});
