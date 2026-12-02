import { expect, test } from "@playwright/test";

const answer = {
  answer: "max_temp is 500 degC [e1]",
  citations: [
    {
      citation_id: "e1",
      evidence_id: "e1",
      doc_id: "eq-m-017",
      doc_version: "3.2",
      section_path: ["4.1"],
      quote: "max_temp | 500 | degC",
      source_uri: "demo://equipment/eq-m-017",
    },
  ],
  decision: { action: "answer", grade: "sufficient", reason: "sufficient", conflict_ids: [] },
  locale: "en",
  degraded: false,
  trace: {},
};

test.beforeEach(async ({ page }) => {
  await page.route("**/query", async (route) => {
    await route.fulfill({ json: answer });
  });
});

test("loads the title", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "DUALIS RAG" })).toBeVisible();
});

test("switches language to Russian", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Русский" }).click();
  await expect(page.getByText("Два справочника. Один проверяемый ответ.")).toBeVisible();
});

test("asks a question and shows citations", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("textbox").fill("max temperature N-204");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("max_temp is 500 degC [e1]")).toBeVisible();
  await expect(page.getByRole("list")).toContainText("eq-m-017");
});