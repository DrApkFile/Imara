import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
const base = process.env.IMARA_WEB_URL ?? "https://imara-omega.vercel.app";
const output =
  process.env.IMARA_CHECK_OUTPUT ?? "../evidence/web/fresh-account";
const address = "g18m7y7a9kdq08k07pcv9jfa7p8s24jk4ha54yrf";
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({ executablePath: "/usr/bin/chromium" });
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
const observations = [],
  errors = [],
  reads = [],
  failures = [];
let grants = 0,
  accounts = 0,
  problem = null;
await page.exposeFunction("qaGrant", () => {
  grants++;
});
await page.exposeFunction("qaAccount", () => {
  accounts++;
  return { address, chainId: "onyx-1", coins: "" };
});
// Select only a public address. Every balance and price comes from the real RPC.
await page.addInitScript(() => {
  window.adena = {
    AddEstablish: async () => {
      await window.qaGrant();
      return { code: 0, status: "success", data: {} };
    },
    GetAccount: async () => ({
      code: 0,
      status: "success",
      data: await window.qaAccount(),
    }),
    DoContract: async () => {
      throw Error("Public-address verification has no signing capability");
    },
  };
});
page.on("pageerror", (e) => errors.push(String(e)));
page.on("requestfailed", (request) => {
  if (request.url().includes("/rpc/"))
    failures.push({ url: request.url(), error: request.failure()?.errorText });
});
page.on("response", async (response) => {
  if (!response.url().includes("/rpc/")) return;
  const url = new URL(response.url());
  const expression = Buffer.from(
    (url.searchParams.get("data") ?? "").replace(/^0x/, ""),
    "hex",
  ).toString();
  try {
    const raw = await response.json(),
      base = raw.result?.response?.ResponseBase ?? raw.result?.response;
    reads.push({
      at: new Date().toISOString(),
      path: url.searchParams.get("path") ?? url.pathname,
      expression,
      http: response.status(),
      error: base?.Error ?? raw.error ?? null,
      text:
        typeof base?.Data === "string"
          ? Buffer.from(base.Data, "base64").toString()
          : null,
    });
  } catch (error) {
    reads.push({ expression, http: response.status(), error: String(error) });
  }
});
const row = (label) =>
  page
    .locator(".detail-row")
    .filter({ has: page.locator("span", { hasText: label }) });
async function capture(name, viewport) {
  await page.screenshot({ path: path.join(output, name), fullPage: true });
  observations.push({
    at: new Date().toISOString(),
    url: page.url(),
    viewport,
    screenshot: name,
    text: await page.locator("main").innerText(),
  });
}
try {
  await page.goto(base + "/borrow?instance=demo", {
    waitUntil: "domcontentloaded",
    timeout: 60000,
  });
  await page.locator(".wallet-button").click();
  await expect(page.locator(".wallet-button")).toContainText("g18m7y7", {
    timeout: 10000,
  });
  await expect(row("Available GNOT")).toContainText("100 GNOT", {
    timeout: 90000,
  });
  await expect(row("Locked collateral")).toContainText("0 GNOT", {
    timeout: 60000,
  });
  await expect(row("Your IMD balance")).toContainText("0 IMD", {
    timeout: 60000,
  });
  await expect(row("IMD needed to close")).toContainText("0 IMD");
  await page.locator("#open-collateral").fill("6");
  await page.locator("#open-borrow").fill("3");
  await expect(
    page.getByText("Position or parameters unavailable", { exact: true }),
  ).toHaveCount(0);
  await page.evaluate(() => document.fonts.ready);
  await expect(
    page.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled({ timeout: 90000 });
  await capture("vercel-fresh-borrow-desktop.png", "1440x1120");
  const before = grants;
  await page.reload();
  await expect(page.locator(".wallet-button")).toContainText("g18m7y7", {
    timeout: 10000,
  });
  await expect(page.locator("#open-collateral")).toHaveValue("6");
  await expect(page.locator("#open-borrow")).toHaveValue("3");
  await expect(
    page.getByRole("button", { name: "Demo", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  expect(grants).toBe(before);
  expect(new URL(page.url()).searchParams.get("instance")).toBe("demo");
  await expect(row("Available GNOT")).toContainText("100 GNOT", {
    timeout: 90000,
  });
  await expect(row("Locked collateral")).toContainText("0 GNOT", {
    timeout: 60000,
  });
  await expect(row("Your IMD balance")).toContainText("0 IMD", {
    timeout: 60000,
  });
  await expect(
    page.getByRole("button", { name: "Refresh", exact: true }),
  ).toBeEnabled({ timeout: 90000 });
  await page.setViewportSize({ width: 390, height: 844 });
  await capture("vercel-fresh-borrow-mobile.png", "390x844");
  await page.setViewportSize({ width: 1440, height: 1120 });
  await page.getByRole("link", { name: "Earn", exact: true }).click();
  await expect(
    page.locator(".stat").filter({ hasText: "Your savings shares" }),
  ).toContainText("0 sIMD", { timeout: 90000 });
  await capture("vercel-fresh-earn-desktop.png", "1440x1120");
  expect(errors).toEqual([]);
  console.log(
    "PASS: Vercel real-RPC fresh address, zero trove/IMD/sIMD, 100 GNOT, persisted form/instance and silent wallet restore. No signing capability.",
  );
} catch (error) {
  problem = String(error);
  try {
    await capture("vercel-fresh-check-failed.png", "current viewport");
  } catch {
    /* Retain original failure. */
  }
  throw error;
} finally {
  fs.writeFileSync(
    path.join(output, "vercel-fresh-account.json"),
    JSON.stringify(
      {
        at: new Date().toISOString(),
        base,
        address,
        realRPC: true,
        wallet:
          "Public-address selection shim; balances and prices are unmodified real RPC data",
        realBroadcasts: 0,
        grants,
        accounts,
        errors,
        problem,
        reads,
        failures,
        observations,
      },
      null,
      2,
    ) + "\n",
  );
  await browser.close();
}
