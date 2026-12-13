import { chromium, expect } from "@playwright/test";
import fs from "node:fs";
const base = process.env.IMARA_WEB_URL ?? "https://imara-omega.vercel.app";
const output = process.env.IMARA_CHECK_OUTPUT ?? "../evidence/gnoswap/vercel";
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE ?? "/usr/bin/chromium" });
const page = await browser.newPage({ viewport: { width: 1440, height: 1120 } });
const errors = [], checks = [];
let failure = null, outage = false;
page.on("pageerror", e => errors.push(String(e)));
await page.route(/\/rpc(?:-backup)?\/abci_query/, route => {
  const url = new URL(route.request().url());
  const expression = Buffer.from((url.searchParams.get("data") ?? "").replace(/^0x/, ""), "hex").toString();
  return outage && expression.startsWith("gno.land/r/gnoswap/pool.") ? route.abort("failed") : route.continue();
});
try {
  await page.goto(base + "/borrow?instance=live", { waitUntil: "domcontentloaded", timeout: 60000 });
  const market = page.getByRole("region", { name: "IMD market price" });
  await expect(market).toContainText(/GNOT (per|\/) IMD/, { timeout: 90000 });
  await expect(market).toContainText("Observed pool");
  await expect(market).toContainText("Target peg");
  await expect(market).toContainText("$1");
  await expect(market.getByRole("link", { name: "Trade on GnoSwap" })).toHaveAttribute("href", /^https:\/\/onyx\.gnoswap\.io\/swap\?from=.*imara.*v2.IMD/);
  checks.push({ check: "Real Live IMD pool spot rate, separate dollar target, matching swap tokens", text: await market.innerText() });
  await page.screenshot({ path: output + "/pool-price-desktop.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: output + "/pool-price-mobile.png", fullPage: true });
  outage = true;
  await page.locator(".workspace-meta").getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(market).toContainText("refreshing");
  await expect(market).toContainText("GNOT");
  checks.push({ check: "Induced pool-read transport failure retains the last actual spot rate", text: await market.innerText() });
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(market).toContainText("Last pool read");
  await expect(market).toContainText("GNOT");
  checks.push({ check: "Reload retains the scoped pool quote while refreshing" });
  await page.getByRole("button", { name: "Demo", exact: true }).click();
  await expect(market).toHaveCount(0);
  checks.push({ check: "Demo never presents the Live pool as Demo IMD liquidity" });
  expect(errors).toEqual([]);
  console.log("PASS: four real-chain pool browser checks; no wallet or transactions.");
} catch (e) {
  failure = String(e);
  await page.screenshot({ path: output + "/pool-browser-failed.png", fullPage: true }).catch(() => {});
  throw e;
} finally {
  fs.writeFileSync(output + "/verification.json", JSON.stringify({ at: new Date().toISOString(), base, checks, errors, failure, realRPC: true, inducedPoolTransportFailures: true, transactions: 0 }, null, 2) + "\n");
  await browser.close();
}
