import { expect, test } from "@playwright/test";

test.describe("read-only SOC dashboard", () => {
  test("loads the overview from the running SOC API", async ({ page }) => {
    const health = await page.request.get("/api/health");
    expect(health.ok()).toBeTruthy();
    expect((await health.json()).status).toBe("ok");

    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Incident overview" })).toBeVisible();
    await expect(page.getByText("READ-ONLY DATA READY")).toBeVisible();
    await expect(page.getByText("No matching incidents")).toBeVisible();

    const search = page.getByRole("textbox", { name: "Search incidents" });
    await search.fill("not-a-real-scenario");
    await expect(page.getByText("No matching incidents")).toBeVisible();

    await page.getByRole("button", { name: "Refresh incidents" }).click();
    await expect(page.getByText("READ-ONLY DATA READY")).toBeVisible();
  });

  test("navigates to the operator manual and its local import entry point", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("link", { name: "Operator manual" }).click();
    await expect(page).toHaveURL(/\/manual$/);
    await expect(page.getByRole("heading", { name: "Operator manual" })).toBeVisible();
    await expect(page.getByText(/public dashboard is a read-only synthetic demonstration/i)).toBeVisible();

    await page.getByRole("link", { name: "OPEN TELEMETRY IMPORT" }).click();
    await expect(page).toHaveURL(/\/ingest$/);
    await expect(page.getByRole("heading", { name: "Import telemetry" })).toBeVisible();
  });

  test("loads provenance view without fabricating links", async ({ page }) => {
    await page.goto("/provenance");
    await expect(page.getByRole("heading", { name: "Provenance graph" })).toBeVisible();
    await expect(page.getByText("GLOBAL EVIDENCE LINEAGE")).toBeVisible();
    await expect(page.getByText(/Scenario membership, matching timestamps, common hosts and IPs/i)).toBeVisible();
    await expect(page.getByText("GRAPH NODES ARE TYPED REFERENCES, NOT ATTACK VERDICTS")).toBeVisible();
  });

  test("keeps LIVE workspace locked until an operator supplies a token", async ({ page }) => {
    await page.goto("/live");
    await expect(page.getByRole("heading", { name: "Live operations" })).toBeVisible();
    await expect(page.getByRole("textbox", { name: "LIVE operator JWT" })).toBeVisible();
    await expect(page.getByRole("button", { name: "CONNECT" })).toBeDisabled();
  });
});
