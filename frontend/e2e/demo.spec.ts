import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.describe("FreshStart E2E Demo & Accessibility", () => {
  test("renders run page with accessible trace and working kill switch", async ({ page }) => {
    await page.goto("/");

    // Verify main landmarks and headings
    await expect(page.getByRole("heading", { level: 1, name: "FreshStart" })).toBeVisible();
    await expect(page.getByRole("complementary", { name: "Agent trace" })).toBeVisible();

    // Verify trace region has aria-live="polite"
    const traceRegion = page.getByRole("complementary", { name: "Agent trace" });
    await expect(traceRegion).toHaveAttribute("aria-live", "polite");

    // Click Kill Button and verify STOPPED state
    const killBtn = page.getByRole("button", { name: "Emergency Kill Switch" });
    await expect(killBtn).toBeVisible();
    await killBtn.click();
    const stoppedBtn = page.getByRole("button", { name: "STOPPED" });
    await expect(stoppedBtn).toBeVisible();
    await expect(stoppedBtn).toBeDisabled();

    // Run axe accessibility scan
    const results = await new AxeBuilder({ page }).analyze();
    const seriousOrCritical = results.violations.filter(
      (v) => v.impact === "serious" || v.impact === "critical",
    );
    expect(seriousOrCritical).toEqual([]);
  });

  test("audit and offers pages pass axe accessibility scans", async ({ page }) => {
    // Audit page
    await page.goto("/audit");
    await expect(page.getByRole("heading", { level: 1, name: "Audit Trail" })).toBeVisible();
    const auditAxe = await new AxeBuilder({ page }).analyze();
    const auditViolations = auditAxe.violations.filter(
      (v) => v.impact === "serious" || v.impact === "critical",
    );
    expect(auditViolations).toEqual([]);

    // Offers page
    await page.goto("/offers");
    await expect(page.getByRole("heading", { level: 1, name: "Verified Offers & Deadlines" })).toBeVisible();
    const offersAxe = await new AxeBuilder({ page }).analyze();
    const offersViolations = offersAxe.violations.filter(
      (v) => v.impact === "serious" || v.impact === "critical",
    );
    expect(offersViolations).toEqual([]);
  });
});
