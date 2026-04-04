import { expect, test } from "@playwright/test";

test("v0.2 navigation smoke", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { name: /ShardOps Control Room|Центр управления/i })).toBeVisible();

  await page.getByRole("link", { name: /Tasks|Задачи/ }).click();
  await expect(page.getByRole("heading", { name: "Task Board" })).toBeVisible();

  await page.getByRole("link", { name: /Agents|Агенты/ }).click();
  await expect(page.getByRole("heading", { name: "Agents" })).toBeVisible();

  await page.getByRole("link", { name: /Repositories|Репозитории/ }).click();
  await expect(page.getByRole("heading", { name: "Repositories" })).toBeVisible();

  await page.getByRole("link", { name: /Goals|Цели/ }).click();
  await expect(page.getByRole("heading").first()).toBeVisible();
});
