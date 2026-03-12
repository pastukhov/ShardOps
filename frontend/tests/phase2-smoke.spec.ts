import { expect, test } from "@playwright/test";

const apiBaseUrl = "http://127.0.0.1:8010/api";

test("phase 2 operator flow works in the browser", async ({ page, request }) => {
  const nonce = Date.now();
  const goalTitle = `Phase 2 browser smoke ${nonce}`;
  const goalDescription = "Browser-level validation for operator console";
  const taskTitle = `Browser task ${nonce}`;

  await page.goto("/");

  await page.getByPlaceholder("Ship MCP adapter skeleton").fill(goalTitle);
  await page.getByPlaceholder("Short operator-facing brief.").fill(goalDescription);
  await page.getByRole("button", { name: "Create goal" }).click();

  await page.waitForURL(/\/goals\/.+/);
  await expect(page.getByRole("heading", { name: goalTitle })).toBeVisible();

  const goalId = page.url().split("/goals/")[1];

  await page.getByRole("button", { name: "Activate goal" }).click();
  await expect(page.locator(".status-pill.status-active").first()).toBeVisible();

  const taskForm = page.locator("form.compact-form");
  await taskForm.getByLabel("Title").fill(taskTitle);
  await taskForm.getByLabel("Description").fill("Created from browser smoke");
  await taskForm.getByRole("button", { name: "Create task" }).click();
  await expect(page.getByRole("link", { name: new RegExp(taskTitle) }).first()).toBeVisible();

  const tasksResponse = await request.get(`${apiBaseUrl}/tasks?goal_id=${goalId}`);
  expect(tasksResponse.ok()).toBeTruthy();
  const tasksBody = await tasksResponse.json();
  const taskId = tasksBody.items.find((item: { title: string }) => item.title === taskTitle)?.id;
  expect(taskId).toBeTruthy();

  const logResponse = await request.post(`${apiBaseUrl}/tasks/${taskId}/logs`, {
    data: {
      level: "error",
      message: "Browser smoke log",
      source: "operator",
      metadata_json: {},
    },
  });
  expect(logResponse.ok()).toBeTruthy();

  const artifactResponse = await request.post(`${apiBaseUrl}/tasks/${taskId}/artifacts`, {
    data: {
      artifact_type: "report",
      name: "Browser smoke report",
      summary: "Browser smoke artifact",
      content_text: "report payload",
      metadata_json: {},
    },
  });
  expect(artifactResponse.ok()).toBeTruthy();

  const approvalResponse = await request.post(
    `${apiBaseUrl}/tasks/${taskId}/approval-request`,
    {
      data: {
        reason: "Need operator confirmation",
        requested_action: "approve browser smoke",
      },
    },
  );
  expect(approvalResponse.ok()).toBeTruthy();
  const approvalBody = await approvalResponse.json();

  await page.goto(`/tasks/${taskId}`);
  await expect(page.getByRole("heading", { name: taskTitle })).toBeVisible();
  await expect(page.getByText("Browser smoke artifact")).toBeVisible();
  await expect(page.getByText("error: Browser smoke log")).toBeVisible();
  await expect(page.getByText("Pending").first()).toBeVisible();

  await page.goto("/approvals");
  const approvalCard = page.locator(".approval-card", { hasText: taskTitle }).first();
  await expect(approvalCard).toBeVisible();
  await approvalCard.getByRole("button", { name: "Approve" }).click();
  await expect(approvalCard).not.toBeVisible();

  await expect
    .poll(async () => {
      const approvedResponse = await request.get(
        `${apiBaseUrl}/approval-requests?status=approved`,
      );
      if (!approvedResponse.ok()) {
        return false;
      }
      const approvedBody = await approvedResponse.json();
      return approvedBody.items.some(
        (item: { id: string }) => item.id === approvalBody.id,
      );
    })
    .toBeTruthy();
});
