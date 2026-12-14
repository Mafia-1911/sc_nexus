import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

const SHOTS = "../../docs/screenshots";

async function setTheme(page: Page, theme: "light" | "dark") {
  await page.evaluate((t) => {
    document.documentElement.dataset.theme = t;
    localStorage.setItem("theme", t);
    window.dispatchEvent(new CustomEvent("themechange", { detail: t }));
  }, theme);
}

test.use({ viewport: { width: 1280, height: 900 } });

// G-1 / A-148: in the cyclone scenario, plans from Chattogram wait for the closure.
test("Route Planner: plans wait for the scenario's disruptions", async ({ page, baseURL }) => {
  test.setTimeout(120_000);
  await page.context().addCookies([{ name: "scenario", value: "cyclone_supplier_delay", url: baseURL! }]);
  await page.goto("/routes");
  await page.waitForLoadState("networkidle"); // hydrated: the button's handler is attached
  await page.getByTestId("plan-route").click();
  const card = page.getByTestId("route-disruptions");
  await expect(card).toBeVisible({ timeout: 60_000 });
  await expect(card).toContainText("Chattogram");
  await expect(page.getByTestId("disruption-delay").first()).toContainText("from disruptions");
  await expect(page.getByTestId("replan-alt")).toContainText("Mongla");
  for (const theme of ["light", "dark"] as const) {
    await setTheme(page, theme);
    await card.scrollIntoViewIfNeeded();
    await page.screenshot({ path: `${SHOTS}/route-disruptions-${theme}.png` });
  }
});

// A-150: the graduation cliff on real rates; duty at stake only with a scenario's order book.
test("Tariff Monitor: LDC graduation cliff and duty on orders", async ({ page, baseURL }) => {
  test.setTimeout(120_000);
  await page.context().addCookies([{ name: "scenario", value: "", url: baseURL! }]);
  await page.goto("/tariffs");
  const card = page.getByTestId("graduation");
  await expect(card).toBeVisible({ timeout: 60_000 });
  await expect(card).toContainText("24 Nov 2029");
  await expect(card).toContainText("9.6–12%");
  await expect(card).not.toContainText("Raw cotton"); // inputs are not exports
  await expect(page.getByTestId("graduation-exposure")).toHaveCount(0);
  await page.context().addCookies([{ name: "scenario", value: "cyclone_supplier_delay", url: baseURL! }]);
  await page.reload();
  const exposure = page.getByTestId("graduation-exposure");
  await expect(exposure).toBeVisible({ timeout: 60_000 });
  await expect(exposure).toContainText("European Union");
  for (const theme of ["light", "dark"] as const) {
    await setTheme(page, theme);
    await card.scrollIntoViewIfNeeded();
    await card.screenshot({ path: `${SHOTS}/tariff-graduation-${theme}.png` });
  }
});

// A-151: a buyer opens a signed link with no account and no scenario cookie.
test("Shipments: a buyer tracking link opens without an account", async ({ page, browser, baseURL }) => {
  test.setTimeout(120_000);
  await page.context().addCookies([{ name: "scenario", value: "cyclone_supplier_delay", url: baseURL! }]);
  await page.goto("/shipments");
  await expect(page.getByTestId("shipments")).toBeVisible({ timeout: 60_000 });
  const href = await page.getByTestId("open-track-link").first().getAttribute("href");
  expect(href).toMatch(/^\/track\/.+/);
  const buyer = await browser.newContext({ viewport: { width: 1280, height: 900 } }); // no cookies
  const view = await buyer.newPage();
  await view.goto(href!);
  await expect(view.getByTestId("track-page")).toBeVisible({ timeout: 60_000 });
  await expect(view.getByTestId("track-eta")).not.toBeEmpty();
  await expect(view.getByTestId("track-legs").locator("li").first()).toBeVisible();
  for (const theme of ["light", "dark"] as const) {
    await setTheme(view, theme);
    await view.screenshot({ path: `${SHOTS}/buyer-tracking-${theme}.png`, fullPage: true });
  }
  await view.goto("/track/not-a-real-token");
  await expect(view.getByTestId("track-invalid")).toBeVisible();
  await buyer.close();
});

// F-6 / A-153: Quality Lab forecasts the selected line's next 10 lots, with its backtest.
test("Quality Lab: next-10-lots forecast with backtest", async ({ page, baseURL }) => {
  test.setTimeout(120_000);
  await page.context().addCookies([{ name: "scenario", value: "cyclone_supplier_delay", url: baseURL! }]);
  await page.goto("/quality");
  const strip = page.getByTestId("next-lots");
  await expect(strip).toBeVisible({ timeout: 60_000 });
  await expect(strip).toContainText("Next 10 lots");
  await expect(strip).toContainText("Backtest");
  await expect(strip.locator("rect")).toHaveCount(11);
  for (const theme of ["light", "dark"] as const) {
    await setTheme(page, theme);
    await strip.scrollIntoViewIfNeeded();
    await page.screenshot({ path: `${SHOTS}/quality-next-lots-${theme}.png` });
  }
});

// F-5 / A-153: the carbon statement behind the buyer link, every leg cited; prints on light paper.
test("Shipments: carbon statement per leg, printable", async ({ page, browser, baseURL }) => {
  test.setTimeout(120_000);
  await page.context().addCookies([{ name: "scenario", value: "cyclone_supplier_delay", url: baseURL! }]);
  await page.goto("/shipments");
  const href = await page.getByTestId("open-carbon-link").first().getAttribute("href");
  expect(href).toMatch(/^\/track\/.+\/carbon$/);
  const buyer = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const view = await buyer.newPage();
  await view.goto(href!);
  await expect(view.getByTestId("carbon-page")).toBeVisible({ timeout: 60_000 });
  await expect(view.getByTestId("carbon-total")).toContainText("CO2e");
  await expect(view.getByTestId("carbon-legs").locator("tbody tr").first()).toContainText("DESNZ");
  await expect(view.getByTestId("carbon-page")).toContainText("Not included");
  for (const theme of ["light", "dark"] as const) {
    await setTheme(view, theme);
    await view.screenshot({ path: `${SHOTS}/carbon-statement-${theme}.png`, fullPage: true });
  }
  await view.emulateMedia({ media: "print" });
  await expect(view.getByTestId("print")).toBeHidden();
  const bg = await view.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(bg).toBe("rgb(255, 255, 255)"); // dark theme still prints on white
  await view.screenshot({ path: `${SHOTS}/carbon-statement-print.png`, fullPage: true });
  await view.goto(href!.replace(/\/track\/[^/]+/, "/track/not-a-real-token"));
  await expect(view.getByTestId("carbon-invalid")).toBeVisible();
  await buyer.close();
});

// F-2 / A-155: radar passes over the anchorage, matched to AIS or not, on real (replayed) data.
test("Ports: satellite radar passes with the AIS match split", async ({ page, baseURL }) => {
  test.setTimeout(120_000);
  await page.context().addCookies([{ name: "scenario", value: "", url: baseURL! }]);
  await page.goto("/ports");
  const panel = page.getByTestId("sar-panel");
  await expect(panel).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("sar-latest")).toContainText("no AIS match");
  await expect(panel).toContainText("non-commercial");
  for (const theme of ["light", "dark"] as const) {
    await setTheme(page, theme);
    await panel.scrollIntoViewIfNeeded();
    await panel.screenshot({ path: `${SHOTS}/ports-sar-${theme}.png` });
  }
});

// The new views in a scenario (the a11y spec covers the real-data pages): no serious violations.
for (const scheme of ["light", "dark"] as const) {
  test(`a11y ${scheme}: scenario shipments, tariffs, quality and buyer links`, async ({ page, baseURL }) => {
    test.setTimeout(120_000);
    await page.emulateMedia({ colorScheme: scheme });
    await page.context().addCookies([{ name: "scenario", value: "cyclone_supplier_delay", url: baseURL! }]);
    await page.goto("/shipments");
    const href = await page.getByTestId("open-track-link").first().getAttribute("href");
    const carbon = await page.getByTestId("open-carbon-link").first().getAttribute("href");
    for (const path of ["/shipments", "/tariffs", "/quality", "/ports", href!, carbon!]) {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
      const bad = violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(bad, `${path}: ${bad.map((v) => `${v.id}: ${v.help}`).join("; ")}`).toEqual([]);
    }
  });
}
