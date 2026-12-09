const { test, expect } = require("@playwright/test");

test("қонақ құпия сөзсіз мәзірді көреді", async ({ page }) => {
  await page.goto("/");
  await page.locator("#role").selectOption("guest");
  await page.locator("#loginForm").locator("button[type=submit]").click();
  await expect(page.locator("#mainScreen")).toBeVisible();
  await page.locator("#menuToggle").click();
  await page.locator("#sidebarNav").getByText("Мәзір", { exact: true }).click();
  await expect(page.locator("#mainContent")).toContainText("Борщ");
});
