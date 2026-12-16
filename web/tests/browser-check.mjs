import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const out = fileURLToPath(new URL("../../evidence/web/", import.meta.url));
fs.mkdirSync(out, { recursive: true });
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE;
const browser = await chromium.launch({
  headless: true,
  ...(executablePath ? { executablePath } : {}),
});
const errors = [],
  observations = [];
const context = await browser.newContext({
  viewport: { width: 1440, height: 1120 },
  deviceScaleFactor: 1,
});
// Public-address selection only. Real RPC data; no signing capability.
await context.addInitScript(() => {
  window.adena = {
    AddEstablish: async () => ({ code: 0, status: "success", data: {} }),
    GetAccount: async () => ({
      code: 0,
      status: "success",
      data: {
        address: "g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh",
        chainId: "onyx-1",
        coins: "",
      },
    }),
    DoContract: async () => {
      throw Error("Read-only browser QA: no broadcasts");
    },
  };
});
const page = await context.newPage();
page.on("pageerror", (e) => errors.push(String(e)));
await page.goto("http://127.0.0.1:5173/borrow", {
  waitUntil: "domcontentloaded",
  timeout: 60000,
});
await expect(page.getByText("reading chain…", { exact: false })).toHaveCount(
  0,
  { timeout: 60000 },
);
await page.locator(".wallet-button").click();
await expect(page.getByText("Reading your position from Onyx…")).toHaveCount(
  0,
  { timeout: 60000 },
);
await expect(
  page.getByRole("heading", { name: "Adjust your trove" }),
).toBeVisible({ timeout: 60000 });
for (const mode of ["live", "demo"]) {
  await page
    .getByRole("button", {
      name: mode === "live" ? "Testnet" : "Demo",
      exact: true,
    })
    .click();
  await expect(page.getByText("reading chain…", { exact: false })).toHaveCount(
    0,
    { timeout: 60000 },
  );
  for (const name of ["Borrow", "Earn", "Redeem", "System"]) {
    await page.getByRole("link", { name, exact: true }).click();
    if (name === "Borrow") {
      await expect(
        page.getByRole("heading", { name: "Adjust your trove" }),
      ).toBeVisible({ timeout: 60000 });
      await page.locator("#adjust-action").selectOption("AddColl");
      await page.locator("#adjust-amount").fill("1");
    }
    if (name === "Redeem")
      await page
        .locator("#redeem-amount")
        .fill(mode === "live" ? "0.005" : "1");
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: path.join(out, mode + "-" + name.toLowerCase() + ".png"),
      fullPage: true,
      timeout: 60000,
    });
    const text = await page.locator("main").innerText(),
      alerts = await page.getByRole("alert").allTextContents();
    expect(alerts, "Panel errors on " + mode + "/" + name).toEqual([]);
    if (mode === "demo")
      await expect(page.locator(".demo-banner")).toBeVisible();
    observations.push({
      mode,
      page: name,
      at: new Date().toISOString(),
      text,
      alerts,
    });
  }
}
await page.setViewportSize({ width: 390, height: 844 });
await page.getByRole("button", { name: "Open navigation" }).click();
await page.getByRole("link", { name: "Borrow", exact: true }).click();
await page.screenshot({
  path: path.join(out, "mobile-demo-borrow.png"),
  fullPage: true,
});
expect(
  await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
).toBe(true);
await page.getByRole("button", { name: "Testnet", exact: true }).click();
await expect(page.getByText("reading chain…", { exact: false })).toHaveCount(
  0,
  { timeout: 60000 },
);
await page.getByRole("button", { name: "Open navigation" }).click();
await page.getByRole("link", { name: "System", exact: true }).click();
await page.screenshot({
  path: path.join(out, "mobile-live-system.png"),
  fullPage: true,
});
expect(
  await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
).toBe(true);
await page.setViewportSize({ width: 1440, height: 1120 });
await page.route("https://rpc.onyx.testnets.gno.land/**", (route) =>
  route.abort("failed"),
);
await page.getByRole("button", { name: "Refresh", exact: true }).click();
await expect(page.locator(".frozen-banner")).toBeVisible({ timeout: 60000 });
await expect(page.getByRole("alert").first()).toBeVisible();
await page.getByRole("link", { name: "Borrow", exact: true }).click();
await expect(
  page.locator("main").getByRole("button", { name: "Open trove", exact: true }),
).toBeDisabled();
await page.screenshot({
  path: path.join(out, "rpc-error-state.png"),
  fullPage: true,
});
fs.writeFileSync(
  path.join(out, "browser-check.json"),
  JSON.stringify(
    {
      at: new Date().toISOString(),
      wallet:
        "Read-only injected public-address selector; real RPC data; DoContract always throws",
      broadcasts: 0,
      errors,
      observations,
      mobileOverflow: false,
      rpcFailureExplained: true,
    },
    null,
    2,
  ) + "\n",
);
expect(errors).toEqual([]);
await browser.close();
console.log(
  "PASS: eight pages, real public-account reads, mobile layouts, RPC failure; zero broadcasts.",
);
